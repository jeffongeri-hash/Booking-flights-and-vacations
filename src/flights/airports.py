"""Airport database and search functionality.

Provides a comprehensive airport lookup with city names, countries, and IATA codes
to help users find flights without needing to know airport codes.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class AirportInfo:
    code: str
    name: str
    city: str
    country: str
    region: str


# Comprehensive airport database — top airports worldwide
AIRPORTS_DB: dict[str, AirportInfo] = {
    # United States — East
    "JFK": AirportInfo("JFK", "John F. Kennedy International", "New York", "US", "North America"),
    "LGA": AirportInfo("LGA", "LaGuardia Airport", "New York", "US", "North America"),
    "EWR": AirportInfo("EWR", "Newark Liberty International", "Newark", "US", "North America"),
    "BOS": AirportInfo("BOS", "Logan International", "Boston", "US", "North America"),
    "PHL": AirportInfo("PHL", "Philadelphia International", "Philadelphia", "US", "North America"),
    "BWI": AirportInfo("BWI", "Baltimore/Washington International", "Baltimore", "US", "North America"),
    "DCA": AirportInfo("DCA", "Ronald Reagan Washington National", "Washington DC", "US", "North America"),
    "IAD": AirportInfo("IAD", "Dulles International", "Washington DC", "US", "North America"),
    "MIA": AirportInfo("MIA", "Miami International", "Miami", "US", "North America"),
    "FLL": AirportInfo("FLL", "Fort Lauderdale-Hollywood International", "Fort Lauderdale", "US", "North America"),
    "MCO": AirportInfo("MCO", "Orlando International", "Orlando", "US", "North America"),
    "TPA": AirportInfo("TPA", "Tampa International", "Tampa", "US", "North America"),
    "ATL": AirportInfo("ATL", "Hartsfield-Jackson Atlanta International", "Atlanta", "US", "North America"),
    "CLT": AirportInfo("CLT", "Charlotte Douglas International", "Charlotte", "US", "North America"),
    "RDU": AirportInfo("RDU", "Raleigh-Durham International", "Raleigh", "US", "North America"),
    "IAH": AirportInfo("IAH", "George Bush Intercontinental", "Houston", "US", "North America"),
    "HOU": AirportInfo("HOU", "William P. Hobby Airport", "Houston", "US", "North America"),
    "DFW": AirportInfo("DFW", "Dallas/Fort Worth International", "Dallas", "US", "North America"),
    "DAL": AirportInfo("DAL", "Dallas Love Field", "Dallas", "US", "North America"),
    "MSY": AirportInfo("MSY", "Louis Armstrong New Orleans International", "New Orleans", "US", "North America"),
    # United States — Midwest
    "ORD": AirportInfo("ORD", "O'Hare International", "Chicago", "US", "North America"),
    "MDW": AirportInfo("MDW", "Chicago Midway International", "Chicago", "US", "North America"),
    "DTW": AirportInfo("DTW", "Detroit Metropolitan Wayne County", "Detroit", "US", "North America"),
    "MSP": AirportInfo("MSP", "Minneapolis-Saint Paul International", "Minneapolis", "US", "North America"),
    "MKE": AirportInfo("MKE", "Milwaukee Mitchell International", "Milwaukee", "US", "North America"),
    "IND": AirportInfo("IND", "Indianapolis International", "Indianapolis", "US", "North America"),
    "CMH": AirportInfo("CMH", "John Glenn Columbus International", "Columbus", "US", "North America"),
    "CLE": AirportInfo("CLE", "Cleveland Hopkins International", "Cleveland", "US", "North America"),
    "PIT": AirportInfo("PIT", "Pittsburgh International", "Pittsburgh", "US", "North America"),
    "STL": AirportInfo("STL", "St. Louis Lambert International", "St. Louis", "US", "North America"),
    "MCI": AirportInfo("MCI", "Kansas City International", "Kansas City", "US", "North America"),
    "OMA": AirportInfo("OMA", "Eppley Airfield", "Omaha", "US", "North America"),
    # United States — West
    "LAX": AirportInfo("LAX", "Los Angeles International", "Los Angeles", "US", "North America"),
    "SFO": AirportInfo("SFO", "San Francisco International", "San Francisco", "US", "North America"),
    "SJC": AirportInfo("SJC", "Norman Y. Mineta San Jose International", "San Jose", "US", "North America"),
    "OAK": AirportInfo("OAK", "Oakland Metropolitan International", "Oakland", "US", "North America"),
    "SEA": AirportInfo("SEA", "Seattle-Tacoma International", "Seattle", "US", "North America"),
    "PDX": AirportInfo("PDX", "Portland International", "Portland", "US", "North America"),
    "LAS": AirportInfo("LAS", "Harry Reid International", "Las Vegas", "US", "North America"),
    "PHX": AirportInfo("PHX", "Phoenix Sky Harbor International", "Phoenix", "US", "North America"),
    "DEN": AirportInfo("DEN", "Denver International", "Denver", "US", "North America"),
    "SLC": AirportInfo("SLC", "Salt Lake City International", "Salt Lake City", "US", "North America"),
    "SAN": AirportInfo("SAN", "San Diego International", "San Diego", "US", "North America"),
    "BUR": AirportInfo("BUR", "Hollywood Burbank Airport", "Burbank", "US", "North America"),
    "LGB": AirportInfo("LGB", "Long Beach Airport", "Long Beach", "US", "North America"),
    "ONT": AirportInfo("ONT", "Ontario International", "Ontario", "US", "North America"),
    "SMF": AirportInfo("SMF", "Sacramento International", "Sacramento", "US", "North America"),
    "RNO": AirportInfo("RNO", "Reno-Tahoe International", "Reno", "US", "North America"),
    "ABQ": AirportInfo("ABQ", "Albuquerque International Sunport", "Albuquerque", "US", "North America"),
    "TUS": AirportInfo("TUS", "Tucson International", "Tucson", "US", "North America"),
    "BOI": AirportInfo("BOI", "Boise Airport", "Boise", "US", "North America"),
    # United States — Hawaii & Alaska
    "HNL": AirportInfo("HNL", "Daniel K. Inouye International", "Honolulu", "US", "North America"),
    "OGG": AirportInfo("OGG", "Kahului Airport", "Maui", "US", "North America"),
    "KOA": AirportInfo("KOA", "Ellison Onizuka Kona International", "Kona", "US", "North America"),
    "ANC": AirportInfo("ANC", "Ted Stevens Anchorage International", "Anchorage", "US", "North America"),
    "FAI": AirportInfo("FAI", "Fairbanks International", "Fairbanks", "US", "North America"),
    # Canada
    "YYZ": AirportInfo("YYZ", "Toronto Pearson International", "Toronto", "Canada", "North America"),
    "YUL": AirportInfo("YUL", "Montréal-Pierre Elliott Trudeau International", "Montreal", "Canada", "North America"),
    "YVR": AirportInfo("YVR", "Vancouver International", "Vancouver", "Canada", "North America"),
    "YYC": AirportInfo("YYC", "Calgary International", "Calgary", "Canada", "North America"),
    "YEG": AirportInfo("YEG", "Edmonton International", "Edmonton", "Canada", "North America"),
    "YOW": AirportInfo("YOW", "Ottawa Macdonald-Cartier International", "Ottawa", "Canada", "North America"),
    # Mexico & Caribbean
    "MEX": AirportInfo("MEX", "Benito Juárez International", "Mexico City", "Mexico", "North America"),
    "CUN": AirportInfo("CUN", "Cancún International", "Cancún", "Mexico", "North America"),
    "SJD": AirportInfo("SJD", "Los Cabos International", "Los Cabos", "Mexico", "North America"),
    "GDL": AirportInfo("GDL", "Miguel Hidalgo y Costilla Guadalajara International", "Guadalajara", "Mexico", "North America"),
    "MTY": AirportInfo("MTY", "Monterrey International", "Monterrey", "Mexico", "North America"),
    "MBJ": AirportInfo("MBJ", "Sangster International", "Montego Bay", "Jamaica", "Caribbean"),
    "NAS": AirportInfo("NAS", "Lynden Pindling International", "Nassau", "Bahamas", "Caribbean"),
    "PUJ": AirportInfo("PUJ", "Punta Cana International", "Punta Cana", "Dominican Republic", "Caribbean"),
    "SDQ": AirportInfo("SDQ", "Las Américas International", "Santo Domingo", "Dominican Republic", "Caribbean"),
    "SJU": AirportInfo("SJU", "Luis Muñoz Marín International", "San Juan", "Puerto Rico", "Caribbean"),
    # UK & Ireland
    "LHR": AirportInfo("LHR", "Heathrow Airport", "London", "UK", "Europe"),
    "LGW": AirportInfo("LGW", "Gatwick Airport", "London", "UK", "Europe"),
    "LCY": AirportInfo("LCY", "London City Airport", "London", "UK", "Europe"),
    "STN": AirportInfo("STN", "Stansted Airport", "London", "UK", "Europe"),
    "MAN": AirportInfo("MAN", "Manchester Airport", "Manchester", "UK", "Europe"),
    "BHX": AirportInfo("BHX", "Birmingham Airport", "Birmingham", "UK", "Europe"),
    "EDI": AirportInfo("EDI", "Edinburgh Airport", "Edinburgh", "UK", "Europe"),
    "GLA": AirportInfo("GLA", "Glasgow Airport", "Glasgow", "UK", "Europe"),
    "DUB": AirportInfo("DUB", "Dublin Airport", "Dublin", "Ireland", "Europe"),
    # Western Europe
    "CDG": AirportInfo("CDG", "Charles de Gaulle Airport", "Paris", "France", "Europe"),
    "ORY": AirportInfo("ORY", "Orly Airport", "Paris", "France", "Europe"),
    "AMS": AirportInfo("AMS", "Amsterdam Schiphol Airport", "Amsterdam", "Netherlands", "Europe"),
    "FRA": AirportInfo("FRA", "Frankfurt Airport", "Frankfurt", "Germany", "Europe"),
    "MUC": AirportInfo("MUC", "Munich Airport", "Munich", "Germany", "Europe"),
    "TXL": AirportInfo("TXL", "Berlin Brandenburg Airport", "Berlin", "Germany", "Europe"),
    "BER": AirportInfo("BER", "Berlin Brandenburg Airport", "Berlin", "Germany", "Europe"),
    "ZRH": AirportInfo("ZRH", "Zurich Airport", "Zurich", "Switzerland", "Europe"),
    "GVA": AirportInfo("GVA", "Geneva Airport", "Geneva", "Switzerland", "Europe"),
    "VIE": AirportInfo("VIE", "Vienna International Airport", "Vienna", "Austria", "Europe"),
    "BRU": AirportInfo("BRU", "Brussels Airport", "Brussels", "Belgium", "Europe"),
    "LUX": AirportInfo("LUX", "Luxembourg Airport", "Luxembourg City", "Luxembourg", "Europe"),
    "CPH": AirportInfo("CPH", "Copenhagen Airport", "Copenhagen", "Denmark", "Europe"),
    "OSL": AirportInfo("OSL", "Oslo Gardermoen Airport", "Oslo", "Norway", "Europe"),
    "ARN": AirportInfo("ARN", "Stockholm Arlanda Airport", "Stockholm", "Sweden", "Europe"),
    "HEL": AirportInfo("HEL", "Helsinki Vantaa Airport", "Helsinki", "Finland", "Europe"),
    "LIS": AirportInfo("LIS", "Lisbon Humberto Delgado Airport", "Lisbon", "Portugal", "Europe"),
    "OPO": AirportInfo("OPO", "Francisco de Sá Carneiro Airport", "Porto", "Portugal", "Europe"),
    "MAD": AirportInfo("MAD", "Adolfo Suárez Madrid-Barajas Airport", "Madrid", "Spain", "Europe"),
    "BCN": AirportInfo("BCN", "Barcelona-El Prat Airport", "Barcelona", "Spain", "Europe"),
    "AGP": AirportInfo("AGP", "Málaga Airport", "Málaga", "Spain", "Europe"),
    "PMI": AirportInfo("PMI", "Palma de Mallorca Airport", "Palma", "Spain", "Europe"),
    "FCO": AirportInfo("FCO", "Leonardo da Vinci International Airport", "Rome", "Italy", "Europe"),
    "MXP": AirportInfo("MXP", "Milan Malpensa Airport", "Milan", "Italy", "Europe"),
    "LIN": AirportInfo("LIN", "Milan Linate Airport", "Milan", "Italy", "Europe"),
    "VCE": AirportInfo("VCE", "Venice Marco Polo Airport", "Venice", "Italy", "Europe"),
    "NAP": AirportInfo("NAP", "Naples International Airport", "Naples", "Italy", "Europe"),
    "ATH": AirportInfo("ATH", "Athens International Airport", "Athens", "Greece", "Europe"),
    "SKG": AirportInfo("SKG", "Thessaloniki Airport", "Thessaloniki", "Greece", "Europe"),
    "WAW": AirportInfo("WAW", "Warsaw Chopin Airport", "Warsaw", "Poland", "Europe"),
    "PRG": AirportInfo("PRG", "Václav Havel Airport Prague", "Prague", "Czech Republic", "Europe"),
    "BUD": AirportInfo("BUD", "Budapest Ferenc Liszt International", "Budapest", "Hungary", "Europe"),
    "OTP": AirportInfo("OTP", "Henri Coandă International Airport", "Bucharest", "Romania", "Europe"),
    # Middle East
    "DXB": AirportInfo("DXB", "Dubai International Airport", "Dubai", "UAE", "Middle East"),
    "AUH": AirportInfo("AUH", "Abu Dhabi International Airport", "Abu Dhabi", "UAE", "Middle East"),
    "DOH": AirportInfo("DOH", "Hamad International Airport", "Doha", "Qatar", "Middle East"),
    "IST": AirportInfo("IST", "Istanbul Airport", "Istanbul", "Turkey", "Middle East"),
    "SAW": AirportInfo("SAW", "Sabiha Gökçen International", "Istanbul", "Turkey", "Middle East"),
    "TLV": AirportInfo("TLV", "Ben Gurion Airport", "Tel Aviv", "Israel", "Middle East"),
    "AMM": AirportInfo("AMM", "Queen Alia International", "Amman", "Jordan", "Middle East"),
    "BEY": AirportInfo("BEY", "Rafic Hariri International", "Beirut", "Lebanon", "Middle East"),
    "KWI": AirportInfo("KWI", "Kuwait International Airport", "Kuwait City", "Kuwait", "Middle East"),
    "BAH": AirportInfo("BAH", "Bahrain International Airport", "Manama", "Bahrain", "Middle East"),
    "RUH": AirportInfo("RUH", "King Khalid International Airport", "Riyadh", "Saudi Arabia", "Middle East"),
    "JED": AirportInfo("JED", "King Abdulaziz International Airport", "Jeddah", "Saudi Arabia", "Middle East"),
    "MCT": AirportInfo("MCT", "Muscat International Airport", "Muscat", "Oman", "Middle East"),
    # Asia — East
    "PEK": AirportInfo("PEK", "Beijing Capital International Airport", "Beijing", "China", "Asia"),
    "PKX": AirportInfo("PKX", "Beijing Daxing International Airport", "Beijing", "China", "Asia"),
    "PVG": AirportInfo("PVG", "Shanghai Pudong International Airport", "Shanghai", "China", "Asia"),
    "SHA": AirportInfo("SHA", "Shanghai Hongqiao International Airport", "Shanghai", "China", "Asia"),
    "CAN": AirportInfo("CAN", "Guangzhou Baiyun International Airport", "Guangzhou", "China", "Asia"),
    "SZX": AirportInfo("SZX", "Shenzhen Bao'an International Airport", "Shenzhen", "China", "Asia"),
    "HKG": AirportInfo("HKG", "Hong Kong International Airport", "Hong Kong", "Hong Kong", "Asia"),
    "TPE": AirportInfo("TPE", "Taiwan Taoyuan International Airport", "Taipei", "Taiwan", "Asia"),
    "NRT": AirportInfo("NRT", "Narita International Airport", "Tokyo", "Japan", "Asia"),
    "HND": AirportInfo("HND", "Tokyo Haneda Airport", "Tokyo", "Japan", "Asia"),
    "KIX": AirportInfo("KIX", "Kansai International Airport", "Osaka", "Japan", "Asia"),
    "NGO": AirportInfo("NGO", "Chubu Centrair International Airport", "Nagoya", "Japan", "Asia"),
    "ICN": AirportInfo("ICN", "Incheon International Airport", "Seoul", "South Korea", "Asia"),
    "GMP": AirportInfo("GMP", "Gimpo International Airport", "Seoul", "South Korea", "Asia"),
    # Asia — Southeast
    "SIN": AirportInfo("SIN", "Singapore Changi Airport", "Singapore", "Singapore", "Asia"),
    "BKK": AirportInfo("BKK", "Suvarnabhumi Airport", "Bangkok", "Thailand", "Asia"),
    "DMK": AirportInfo("DMK", "Don Mueang International Airport", "Bangkok", "Thailand", "Asia"),
    "CNX": AirportInfo("CNX", "Chiang Mai International Airport", "Chiang Mai", "Thailand", "Asia"),
    "HKT": AirportInfo("HKT", "Phuket International Airport", "Phuket", "Thailand", "Asia"),
    "KUL": AirportInfo("KUL", "Kuala Lumpur International Airport", "Kuala Lumpur", "Malaysia", "Asia"),
    "CGK": AirportInfo("CGK", "Soekarno-Hatta International Airport", "Jakarta", "Indonesia", "Asia"),
    "DPS": AirportInfo("DPS", "Ngurah Rai International Airport", "Bali", "Indonesia", "Asia"),
    "MNL": AirportInfo("MNL", "Ninoy Aquino International Airport", "Manila", "Philippines", "Asia"),
    "SGN": AirportInfo("SGN", "Tan Son Nhat International Airport", "Ho Chi Minh City", "Vietnam", "Asia"),
    "HAN": AirportInfo("HAN", "Noi Bai International Airport", "Hanoi", "Vietnam", "Asia"),
    "RGN": AirportInfo("RGN", "Yangon International Airport", "Yangon", "Myanmar", "Asia"),
    # Asia — South
    "BOM": AirportInfo("BOM", "Chhatrapati Shivaji Maharaj International", "Mumbai", "India", "Asia"),
    "DEL": AirportInfo("DEL", "Indira Gandhi International Airport", "New Delhi", "India", "Asia"),
    "BLR": AirportInfo("BLR", "Kempegowda International Airport", "Bangalore", "India", "Asia"),
    "MAA": AirportInfo("MAA", "Chennai International Airport", "Chennai", "India", "Asia"),
    "CCU": AirportInfo("CCU", "Netaji Subhas Chandra Bose International", "Kolkata", "India", "Asia"),
    "HYD": AirportInfo("HYD", "Rajiv Gandhi International Airport", "Hyderabad", "India", "Asia"),
    "CMB": AirportInfo("CMB", "Bandaranaike International Airport", "Colombo", "Sri Lanka", "Asia"),
    "DAC": AirportInfo("DAC", "Hazrat Shahjalal International Airport", "Dhaka", "Bangladesh", "Asia"),
    "KTM": AirportInfo("KTM", "Tribhuvan International Airport", "Kathmandu", "Nepal", "Asia"),
    "KHI": AirportInfo("KHI", "Jinnah International Airport", "Karachi", "Pakistan", "Asia"),
    "LHE": AirportInfo("LHE", "Allama Iqbal International Airport", "Lahore", "Pakistan", "Asia"),
    # Australia & New Zealand
    "SYD": AirportInfo("SYD", "Sydney Kingsford Smith Airport", "Sydney", "Australia", "Oceania"),
    "MEL": AirportInfo("MEL", "Melbourne Airport", "Melbourne", "Australia", "Oceania"),
    "BNE": AirportInfo("BNE", "Brisbane Airport", "Brisbane", "Australia", "Oceania"),
    "PER": AirportInfo("PER", "Perth Airport", "Perth", "Australia", "Oceania"),
    "ADL": AirportInfo("ADL", "Adelaide Airport", "Adelaide", "Australia", "Oceania"),
    "AKL": AirportInfo("AKL", "Auckland Airport", "Auckland", "New Zealand", "Oceania"),
    "CHC": AirportInfo("CHC", "Christchurch Airport", "Christchurch", "New Zealand", "Oceania"),
    "WLG": AirportInfo("WLG", "Wellington Airport", "Wellington", "New Zealand", "Oceania"),
    # Africa
    "JNB": AirportInfo("JNB", "O.R. Tambo International Airport", "Johannesburg", "South Africa", "Africa"),
    "CPT": AirportInfo("CPT", "Cape Town International Airport", "Cape Town", "South Africa", "Africa"),
    "DUR": AirportInfo("DUR", "King Shaka International Airport", "Durban", "South Africa", "Africa"),
    "NBO": AirportInfo("NBO", "Jomo Kenyatta International Airport", "Nairobi", "Kenya", "Africa"),
    "ADD": AirportInfo("ADD", "Addis Ababa Bole International Airport", "Addis Ababa", "Ethiopia", "Africa"),
    "LOS": AirportInfo("LOS", "Murtala Muhammed International Airport", "Lagos", "Nigeria", "Africa"),
    "ACC": AirportInfo("ACC", "Kotoka International Airport", "Accra", "Ghana", "Africa"),
    "CAI": AirportInfo("CAI", "Cairo International Airport", "Cairo", "Egypt", "Africa"),
    "CMN": AirportInfo("CMN", "Mohammed V International Airport", "Casablanca", "Morocco", "Africa"),
    "TUN": AirportInfo("TUN", "Tunis-Carthage International Airport", "Tunis", "Tunisia", "Africa"),
    # South America
    "GRU": AirportInfo("GRU", "São Paulo/Guarulhos International Airport", "São Paulo", "Brazil", "South America"),
    "CGH": AirportInfo("CGH", "São Paulo Congonhas Airport", "São Paulo", "Brazil", "South America"),
    "GIG": AirportInfo("GIG", "Rio de Janeiro/Galeão International Airport", "Rio de Janeiro", "Brazil", "South America"),
    "BSB": AirportInfo("BSB", "Brasília International Airport", "Brasília", "Brazil", "South America"),
    "FOR": AirportInfo("FOR", "Pinto Martins International Airport", "Fortaleza", "Brazil", "South America"),
    "EZE": AirportInfo("EZE", "Ministro Pistarini International Airport", "Buenos Aires", "Argentina", "South America"),
    "AEP": AirportInfo("AEP", "Aeroparque Jorge Newbery", "Buenos Aires", "Argentina", "South America"),
    "SCL": AirportInfo("SCL", "Arturo Merino Benítez International Airport", "Santiago", "Chile", "South America"),
    "BOG": AirportInfo("BOG", "El Dorado International Airport", "Bogotá", "Colombia", "South America"),
    "MDE": AirportInfo("MDE", "José María Córdova International Airport", "Medellín", "Colombia", "South America"),
    "LIM": AirportInfo("LIM", "Jorge Chávez International Airport", "Lima", "Peru", "South America"),
    "UIO": AirportInfo("UIO", "Mariscal Sucre International Airport", "Quito", "Ecuador", "South America"),
    "GYE": AirportInfo("GYE", "José Joaquín de Olmedo International Airport", "Guayaquil", "Ecuador", "South America"),
    "MVD": AirportInfo("MVD", "Carrasco International Airport", "Montevideo", "Uruguay", "South America"),
    "ASU": AirportInfo("ASU", "Silvio Pettirossi International Airport", "Asunción", "Paraguay", "South America"),
    "VVI": AirportInfo("VVI", "Viru Viru International Airport", "Santa Cruz", "Bolivia", "South America"),
    # Central America
    "PTY": AirportInfo("PTY", "Tocumen International Airport", "Panama City", "Panama", "Central America"),
    "SJO": AirportInfo("SJO", "Juan Santamaría International Airport", "San José", "Costa Rica", "Central America"),
    "GUA": AirportInfo("GUA", "La Aurora International Airport", "Guatemala City", "Guatemala", "Central America"),
    "SAL": AirportInfo("SAL", "Monseñor Óscar Arnulfo Romero International", "San Salvador", "El Salvador", "Central America"),
    "MGA": AirportInfo("MGA", "Augusto C. Sandino International Airport", "Managua", "Nicaragua", "Central America"),
    "TGU": AirportInfo("TGU", "Toncontín International Airport", "Tegucigalpa", "Honduras", "Central America"),
    "BZE": AirportInfo("BZE", "Philip S. W. Goldson International Airport", "Belize City", "Belize", "Central America"),
    # Russia & Central Asia
    "SVO": AirportInfo("SVO", "Sheremetyevo International Airport", "Moscow", "Russia", "Europe"),
    "DME": AirportInfo("DME", "Domodedovo International Airport", "Moscow", "Russia", "Europe"),
    "LED": AirportInfo("LED", "Pulkovo Airport", "St. Petersburg", "Russia", "Europe"),
    "ALA": AirportInfo("ALA", "Almaty International Airport", "Almaty", "Kazakhstan", "Asia"),
    "TAS": AirportInfo("TAS", "Islam Karimov Tashkent International Airport", "Tashkent", "Uzbekistan", "Asia"),
}


def search_airports(query: str) -> list[AirportInfo]:
    """Search airports by IATA code, city, or airport name.

    Returns up to 10 results ordered by match quality (exact code match first).
    """
    query_lower = query.strip().lower()
    if not query_lower:
        return []

    exact_code = []
    city_matches = []
    name_matches = []

    for airport in AIRPORTS_DB.values():
        if airport.code.lower() == query_lower:
            exact_code.append(airport)
        elif query_lower in airport.city.lower():
            city_matches.append(airport)
        elif query_lower in airport.name.lower():
            name_matches.append(airport)

    results = exact_code + city_matches + name_matches
    return results[:10]


def get_airport(code: str) -> Optional[AirportInfo]:
    """Get airport info by exact IATA code."""
    return AIRPORTS_DB.get(code.strip().upper())


def get_airports_in_city(city: str) -> list[AirportInfo]:
    """Get all airports serving a city."""
    city_lower = city.strip().lower()
    return [a for a in AIRPORTS_DB.values() if city_lower in a.city.lower()]


def format_airport(airport: AirportInfo) -> str:
    """Format airport for display."""
    return f"{airport.code} — {airport.name} ({airport.city}, {airport.country})"
