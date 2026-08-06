#!/usr/bin/env python3
"""Generate a Danish astronomy calendar as an iCalendar subscription feed.

Pure standard-library implementation. Full moon and seasonal times use
Jean Meeus-style approximations suitable for a public observing calendar.
Meteor maxima are planning dates and may shift slightly year to year.
"""
from __future__ import annotations

import argparse
import calendar
import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Copenhagen")
UTC = timezone.utc

FULL_MOON_NAMES = {
    1: "Ulvemåne",
    2: "Snemåne",
    3: "Ormemåne",
    4: "Lyserød måne",
    5: "Blomstermåne",
    6: "Jordbærmåne",
    7: "Bukkemåne",
    8: "Størmåne",
    9: "Høstmåne",
    10: "Jægermåne",
    11: "Bævermåne",
    12: "Koldmåne",
}

# Planning dates for recurring annual showers, tuned for northern Europe.
METEOR_SHOWERS = [
    (1, 3, "Kvadrantiderne", "Bedst efter midnat og før daggry. Kort, skarpt maksimum; find et mørkt sted med frit udsyn mod nordøst."),
    (4, 22, "Lyriderne", "Bedst sent på natten og før daggry. Ofte 10–20 meteorer i timen under mørk himmel."),
    (5, 6, "Eta-Aquariiderne", "Bedst før daggry. Radianten står lavt fra Danmark, men enkelte hurtige meteorer kan ses."),
    (7, 30, "Sydlige Delta-Aquariider", "Bedst efter midnat. Radianten står lavt fra Danmark; kig mod syd og sydøst."),
    (8, 13, "Perseiderne", "Årets mest populære meteorregn. Se fra ca. kl. 23 til daggry; giv øjnene 20–30 minutter til at vænne sig til mørket."),
    (10, 8, "Draconiderne", "Bedst tidligt på aftenen. Aktiviteten varierer meget fra år til år."),
    (10, 21, "Orioniderne", "Bedst efter midnat og før daggry. Hurtige meteorer fra Halleys komet."),
    (11, 5, "Sydlige Taurider", "Få meteorer, men ofte langsomme og meget klare ildkugler."),
    (11, 12, "Nordlige Taurider", "Få meteorer, men gode muligheder for klare ildkugler gennem en længere periode."),
    (11, 17, "Leoniderne", "Bedst efter midnat. Normalt moderat aktivitet, men berømt for sjældne meteorstorme."),
    (12, 14, "Geminiderne", "En af årets bedste meteorregne. Kan ses hele aftenen og natten; mange klare og langsomme meteorer."),
    (12, 22, "Ursiderne", "En mindre meteorregn omkring vintersolhverv. Bedst sent på natten."),
]

SEASONAL_EVENTS = [
    (1, 15, "Vinterhimlen er bedst", "Orion, Sirius, Tyren og Plejaderne står flot på aftenhimlen. Lange mørke nætter giver gode observationsforhold."),
    (3, 1, "Galaksesæsonen begynder", "Foråret er godt til galakser i Løven, Jomfruen og Store Bjørn. En kikkert eller et lille teleskop hjælper."),
    (3, 15, "Zodiakallys om aftenen", "Omkring nymåne kan en svag lyskile ses mod vest efter tusmørket fra et meget mørkt sted."),
    (4, 15, "Karlsvognen står højt", "Forårsaftener er gode til at bruge Karlsvognen som vejviser til Nordstjernen, Arcturus og Spica."),
    (5, 20, "Sæson for lysende natskyer", "Fra slutningen af maj til begyndelsen af august kan sølvblå natskyer ses lavt mod nord omkring midnat."),
    (6, 15, "De lyse nætter", "I Danmark bliver himlen ikke helt astronomisk mørk omkring midsommer. Fokusér på Månen, planeter og lysende natskyer."),
    (7, 15, "Sommertrianglen", "Vega, Deneb og Altair danner Sommertrianglen og er en god indgang til sommerens stjernehimmel."),
    (8, 20, "Mælkevejssæson", "Fra sensommer til tidligt efterår er Mælkevejen tydeligst fra mørke steder uden måneskin."),
    (9, 15, "Nordlyssæsonen begynder", "Fra efterårsjævndøgn til forår er mørket tilbage. Kig mod nord ved høj solaktivitet og klar himmel."),
    (9, 25, "Andromedagalaksen", "Andromedagalaksen står godt på efterårshimlen og kan ses med det blotte øje fra et mørkt sted."),
    (10, 15, "Zodiakallys før daggry", "Omkring nymåne kan zodiakallyset ses som en svag lyskile mod øst før morgengry."),
    (11, 15, "Plejaderne og vinterstjernerne vender tilbage", "Tyren, Plejaderne og Orion bliver igen markante på aftenhimlen."),
    (12, 15, "Årets længste astronominætter", "Udnyt de lange nætter til stjernebilleder, meteorregn og observation med kikkert eller teleskop."),
]

@dataclass
class Event:
    uid: str
    title: str
    description: str
    start: datetime | date
    end: datetime | date
    categories: str


def sin_deg(x: float) -> float: return math.sin(math.radians(x))
def cos_deg(x: float) -> float: return math.cos(math.radians(x))


def jd_to_datetime(jd: float) -> datetime:
    """Convert Julian Day to aware UTC datetime."""
    jd += 0.5
    z = int(jd)
    f = jd - z
    if z < 2299161:
        a = z
    else:
        alpha = int((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - alpha // 4
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day = b - d - int(30.6001 * e) + f
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    day_int = int(day)
    seconds = round((day - day_int) * 86400)
    return datetime(year, month, day_int, tzinfo=UTC) + timedelta(seconds=seconds)


def full_moon_jde(k: float) -> float:
    """Meeus, Astronomical Algorithms, chapter 49: full moon approximation."""
    t = k / 1236.85
    e = 1 - 0.002516*t - 0.0000074*t*t
    jde = 2451550.09765 + 29.530588853*k + 0.0001337*t*t - 0.000000150*t**3 + 0.00000000073*t**4
    m = 2.5534 + 29.10535670*k - 0.0000014*t*t - 0.00000011*t**3
    mp = 201.5643 + 385.81693528*k + 0.0107582*t*t + 0.00001238*t**3 - 0.000000058*t**4
    f = 160.7108 + 390.67050284*k - 0.0016118*t*t - 0.00000227*t**3 + 0.000000011*t**4
    omega = 124.7746 - 1.56375588*k + 0.0020672*t*t + 0.00000215*t**3
    corr = (
        -0.40614*sin_deg(mp) + 0.17302*e*sin_deg(m) + 0.01614*sin_deg(2*mp)
        + 0.01043*sin_deg(2*f) + 0.00734*e*sin_deg(mp-m) - 0.00515*e*sin_deg(mp+m)
        + 0.00209*e*e*sin_deg(2*m) - 0.00111*sin_deg(mp-2*f) - 0.00057*sin_deg(mp+2*f)
        + 0.00056*e*sin_deg(2*mp+m) - 0.00042*sin_deg(3*mp) + 0.00042*e*sin_deg(m+2*f)
        + 0.00038*e*sin_deg(m-2*f) - 0.00024*e*sin_deg(2*mp-m) - 0.00017*sin_deg(omega)
        - 0.00007*sin_deg(mp+2*m) + 0.00004*sin_deg(2*mp-2*f) + 0.00004*sin_deg(3*m)
        + 0.00003*sin_deg(mp+m-2*f) + 0.00003*sin_deg(2*mp+2*f) - 0.00003*sin_deg(mp+m+2*f)
        + 0.00003*sin_deg(mp-m+2*f) - 0.00002*sin_deg(mp-m-2*f) - 0.00002*sin_deg(3*mp+m)
        + 0.00002*sin_deg(4*mp)
    )
    a = [
        299.77 + 0.107408*k - 0.009173*t*t,
        251.88 + 0.016321*k,
        251.83 + 26.651886*k,
        349.42 + 36.412478*k,
        84.66 + 18.206239*k,
        141.74 + 53.303771*k,
        207.14 + 2.453732*k,
        154.84 + 7.306860*k,
        34.52 + 27.261239*k,
        207.19 + 0.121824*k,
        291.34 + 1.844379*k,
        161.72 + 24.198154*k,
        239.56 + 25.513099*k,
        331.55 + 3.592518*k,
    ]
    additive = (0.000325*sin_deg(a[0]) + 0.000165*sin_deg(a[1]) + 0.000164*sin_deg(a[2])
        + 0.000126*sin_deg(a[3]) + 0.000110*sin_deg(a[4]) + 0.000062*sin_deg(a[5])
        + 0.000060*sin_deg(a[6]) + 0.000056*sin_deg(a[7]) + 0.000047*sin_deg(a[8])
        + 0.000042*sin_deg(a[9]) + 0.000040*sin_deg(a[10]) + 0.000037*sin_deg(a[11])
        + 0.000035*sin_deg(a[12]) + 0.000023*sin_deg(a[13]))
    return jde + corr + additive


def full_moons_for_year(year: int) -> list[datetime]:
    approx_k = math.floor((year - 2000) * 12.3685) - 2
    out = []
    for n in range(18):
        k = approx_k + n + 0.5
        dt = jd_to_datetime(full_moon_jde(k))
        if dt.year == year:
            out.append(dt)
    return out


def season_jde(year: int, which: str) -> float:
    """Meeus polynomial + periodic correction for equinoxes/solstices."""
    y = (year - 2000) / 1000
    coeffs = {
        "march": (2451623.80984, 365242.37404, 0.05169, -0.00411, -0.00057),
        "june": (2451716.56767, 365241.62603, 0.00325, 0.00888, -0.00030),
        "september": (2451810.21715, 365242.01767, -0.11575, 0.00337, 0.00078),
        "december": (2451900.05952, 365242.74049, -0.06223, -0.00823, 0.00032),
    }
    a,b,c,d,e = coeffs[which]
    jde0 = a + b*y + c*y*y + d*y**3 + e*y**4
    t = (jde0 - 2451545.0) / 36525
    w = 35999.373*t - 2.47
    dl = 1 + 0.0334*cos_deg(w) + 0.0007*cos_deg(2*w)
    terms = [(485,324.96,1934.136),(203,337.23,32964.467),(199,342.08,20.186),(182,27.85,445267.112),(156,73.14,45036.886),(136,171.52,22518.443),(77,222.54,65928.934),(74,296.72,3034.906),(70,243.58,9037.513),(58,119.81,33718.147),(52,297.17,150.678),(50,21.02,2281.226),(45,247.54,29929.562),(44,325.15,31555.956),(29,60.93,4443.417),(18,155.12,67555.328),(17,288.79,4562.452),(16,198.04,62894.029),(14,199.76,31436.921),(12,95.39,14577.848),(12,287.11,31931.756),(12,320.81,34777.259),(9,227.73,1222.114),(8,15.45,16859.074)]
    s = sum(a*cos_deg(b+c*t) for a,b,c in terms)
    return jde0 + 0.00001*s/dl


def esc(text: str) -> str:
    return text.replace('\\','\\\\').replace(';','\\;').replace(',','\\,').replace('\n','\\n')


def fold(line: str) -> str:
    parts=[]
    while len(line.encode('utf-8')) > 73:
        cut=70
        while len(line[:cut].encode('utf-8')) > 73: cut -= 1
        parts.append(line[:cut]); line=' '+line[cut:]
    parts.append(line)
    return '\r\n'.join(parts)


def format_dt(value: datetime | date, end=False) -> tuple[str,str]:
    if isinstance(value, datetime):
        return ("DTEND" if end else "DTSTART", value.astimezone(UTC).strftime('%Y%m%dT%H%M%SZ'))
    return (("DTEND;VALUE=DATE" if end else "DTSTART;VALUE=DATE"), value.strftime('%Y%m%d'))


def build_events(start_year: int, years: int) -> list[Event]:
    events=[]
    for year in range(start_year, start_year+years):
        moons=full_moons_for_year(year)
        month_counts={}
        for dt_utc in moons:
            local=dt_utc.astimezone(TZ)
            m=local.month
            month_counts[m]=month_counts.get(m,0)+1
            name=FULL_MOON_NAMES[m] if month_counts[m]==1 else "Blå måne"
            title=f"🌕 Fuldmåne – {name}"
            desc=f"Fuldmånen kulminerer cirka kl. {local:%H:%M} dansk tid. Det traditionelle månedsnavn er {name.lower()}."
            events.append(Event(f"fullmoon-{dt_utc:%Y%m%d%H%M}@astronomikalender",title,desc,dt_utc,dt_utc+timedelta(hours=1),"Månen"))

        for key,title in [("march","Forårsjævndøgn"),("june","Sommersolhverv"),("september","Efterårsjævndøgn"),("december","Vintersolhverv")]:
            dt=jd_to_datetime(season_jde(year,key)); local=dt.astimezone(TZ)
            desc=f"Astronomisk {title.lower()} indtræffer cirka kl. {local:%H:%M} dansk tid."
            events.append(Event(f"season-{key}-{year}@astronomikalender",f"☀️ {title}",desc,dt,dt+timedelta(hours=1),"Årstider"))

        for month,day,name,desc in METEOR_SHOWERS:
            start=date(year,month,day)
            events.append(Event(f"meteor-{name.lower().replace(' ','-')}-{year}@astronomikalender",f"☄️ {name} – forventet maksimum",desc+" Maksimum er en prognose og kan forskydes; tjek altid årets IMO-kalender tæt på datoen.",start,start+timedelta(days=1),"Meteorregn"))

        for month,day,title,desc in SEASONAL_EVENTS:
            start=date(year,month,day)
            events.append(Event(f"seasonal-{month:02d}{day:02d}-{year}@astronomikalender",f"✨ {title}",desc,start,start+timedelta(days=1),"Sæsonens himmel"))
      
        # Særlige astronomiske begivenheder
        if year == 2026:
            start = date(2026, 8, 12)
            events.append(
                Event(
                    "solar-eclipse-20260812@astronomikalender",
                    "🌑 Solformørkelse",
                    "Stor delvis solformørkelse synlig fra Danmark om aftenen mellem 19.10 og 20.50. Maximum 20.04 "
                    "Brug altid godkendte solformørkelsesbriller ved observation af Solen.",
                    start,
                    start + timedelta(days=1),
                    "Solformørkelse"
                )
            )
    
    def sort_key(ev):
        if isinstance(ev.start, datetime):
            return ev.start.astimezone(UTC)
        return datetime.combine(ev.start, datetime.min.time(), tzinfo=UTC)
    return sorted(events, key=sort_key)


def write_ics(events: list[Event], path: Path) -> None:
    now=datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')
    lines=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Astronomikalender Danmark//DA","CALSCALE:GREGORIAN","METHOD:PUBLISH","X-WR-CALNAME:Astronomikalender Danmark","X-WR-TIMEZONE:Europe/Copenhagen","X-WR-CALDESC:Fuldmåner, meteorregn og sæsonens stjernehimmel set fra Danmark.","REFRESH-INTERVAL;VALUE=DURATION:P1D","X-PUBLISHED-TTL:PT24H"]
    for ev in events:
        sk,sv=format_dt(ev.start); ek,evv=format_dt(ev.end,True)
        lines += ["BEGIN:VEVENT",f"UID:{ev.uid}",f"DTSTAMP:{now}",f"{sk}:{sv}",f"{ek}:{evv}",f"SUMMARY:{esc(ev.title)}",f"DESCRIPTION:{esc(ev.description)}",f"CATEGORIES:{esc(ev.categories)}","TRANSP:TRANSPARENT","END:VEVENT"]
    lines.append("END:VCALENDAR")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('\r\n'.join(fold(x) for x in lines)+'\r\n',encoding='utf-8')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--start-year',type=int,default=datetime.now(TZ).year)
    p.add_argument('--years',type=int,default=6)
    p.add_argument('--output',type=Path,default=Path('docs/astronomikalender.ics'))
    a=p.parse_args()
    events=build_events(a.start_year,a.years)
    write_ics(events,a.output)
    print(f"Skrev {len(events)} begivenheder til {a.output}")

if __name__=='__main__': main()
