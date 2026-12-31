"""Airports we know: city -> codes, other names, position of the first airport, and what the airport is called."""
AIR = {
    'Delhi': ('DEL DXN HDO', 'new delhi|new_delhi|new-delhi|delhi'), 'Goa': ('GOI GOX', 'goa'), 'Mumbai': ('BOM NMI', 'navi mumbai|mumbai'),
    'Jaipur': ('JAI', 'jaipur'), 'Srinagar': ('SXR', 'srinagar'), 'Chennai': ('MAA', 'chennai'), 'Kochi': ('COK', 'kochi|cochin'),
    'Kolkata': ('CCU', 'kolkata'), 'Bagdogra': ('IXB', 'bagdogra|siliguri'), 'Bengaluru': ('BLR', 'bengaluru|bangalore'),
    'Varanasi': ('VNS', 'varanasi'), 'Hyderabad': ('HYD', 'hyderabad'), 'Udaipur': ('UDR', 'udaipur'), 'Pune': ('PNQ', 'pune'),
    'Amritsar': ('ATQ', 'amritsar'), 'Ahmedabad': ('AMD', 'ahmedabad'), 'Leh': ('IXL', 'leh'), 'Guwahati': ('GAU', 'guwahati'),
    'Port Blair': ('IXZ', 'port[ _-]blair|sri[ _-]vijaya[ _-]puram'), 'Jammu': ('IXJ', 'jammu'), 'Lucknow': ('LKO', 'lucknow'),
    'Chandigarh': ('IXC', 'chandigarh'), 'Dehradun': ('DED', 'dehradun'), 'Jodhpur': ('JDH', 'jodhpur'), 'Indore': ('IDR', 'indore'),
    'Thiruvananthapuram': ('TRV', 'thiruvananthapuram|trivandrum'), 'Bhubaneswar': ('BBI', 'bhubaneswar'), 'Patna': ('PAT', 'patna'),
    'Nagpur': ('NAG', 'nagpur'), 'Coimbatore': ('CJB', 'coimbatore'), 'Visakhapatnam': ('VTZ', 'visakhapatnam|vizag'),
}
# where the airport is, for the ride to the room
SPOT = {'DEL': (28.556, 77.100), 'DXN': (28.176, 77.610), 'HDO': (28.708, 77.358), 'NMI': (18.990, 73.070), 'GOI': (15.380, 73.831), 'GOX': (15.744, 73.866), 'BOM': (19.090, 72.866), 'JAI': (26.824, 75.812),
        'SXR': (33.987, 74.774), 'MAA': (12.990, 80.169), 'COK': (10.152, 76.402), 'CCU': (22.655, 88.447), 'IXB': (26.681, 88.329),
        'BLR': (13.199, 77.706), 'VNS': (25.452, 82.859), 'HYD': (17.231, 78.430), 'UDR': (24.618, 73.896), 'PNQ': (18.582, 73.920),
        'ATQ': (31.710, 74.797), 'AMD': (23.077, 72.635), 'IXL': (34.136, 77.547), 'GAU': (26.106, 91.586), 'IXZ': (11.641, 92.730),
        'IXJ': (32.689, 74.837), 'LKO': (26.761, 80.889), 'IXC': (30.674, 76.789), 'DED': (30.190, 78.180), 'JDH': (26.251, 73.049),
        'IDR': (22.722, 75.801), 'TRV': (8.482, 76.920), 'BBI': (20.244, 85.818), 'PAT': (25.591, 85.088), 'NAG': (21.092, 79.047),
        'CJB': (11.030, 77.043), 'VTZ': (17.721, 83.224)}
NAME = {'GOI': 'Goa Dabolim (GOI, south)', 'GOX': 'Goa Mopa (GOX, north)', 'DEL': 'Delhi (DEL)', 'DXN': 'Noida (DXN)', 'BOM': 'Mumbai (BOM)', 'NMI': 'Navi Mumbai (NMI)'}
GATE = {'Munnar': 'Kochi', 'Gangtok': 'Bagdogra', 'Darjeeling': 'Bagdogra', 'Gulmarg': 'Srinagar', 'Pahalgam': 'Srinagar', 'Rishikesh': 'Dehradun', 'Mussoorie': 'Dehradun'}
STAY = {'Goa': 'Calangute'}  # the area we price the room and the ride for, when a place is a whole state


def codes(city):
    return AIR[city][0].split()


def gateway(place):
    city = GATE.get(place, place)
    return city if city in AIR else None
