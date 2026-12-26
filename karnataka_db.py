"""
karnataka_db.py
---------------
Structured reference database of:
  1. BBMP Bengaluru Administrative Zones, Official Ward Numbers & Names
     (198-ward tax-record structure still widely referenced on official portals),
     Sub-Divisions, Tax Zones (A-F estimate), Coordinates, and Sub-Areas/Layouts.
  2. Karnataka Statewide Districts & Urban Local Bodies (ULBs):
     City Corporations, CMCs, TMCs, and Town Panchayats (small towns)
     sourced from official Karnataka DMA / NIC district listings.
  3. Official live government directory URLs for verifying boundary updates.

Note: Live government databases (BBMP/GBA, DMA e-Aasthi, e-Swathu, Panchatantra)
      do not publish open real-time REST APIs. This local prototype database
      reflects publicly listed official ward/ULB names and lets users freely edit
      their Ward Number, Zone, or Sub-Area if a boundary changes.
"""

OFFICIAL_DIRECTORY_LINKS = [
    {
        "name_en": "GBA / BBMP e-Aasthi (Bengaluru Ward List)",
        "name_kn": "GBA / BBMP ಇ-ಆಸ್ತಿ (ಬೆಂಗಳೂರು ವಾರ್ಡ್ ಪಟ್ಟಿ)",
        "url": "https://gbaeaasthi.karnataka.gov.in",
    },
    {
        "name_en": "BBMP Property Tax Portal",
        "name_kn": "BBMP ಆಸ್ತಿ ತೆರಿಗೆ ಪೋರ್ಟಲ್",
        "url": "https://bbmptax.karnataka.gov.in",
    },
    {
        "name_en": "DMA Karnataka (All ULBs / Towns)",
        "name_kn": "DMA ಕರ್ನಾಟಕ (ಎಲ್ಲಾ ನಗರಸಭೆ/ಪಟ್ಟಣಗಳು)",
        "url": "https://dma.karnataka.gov.in",
    },
    {
        "name_en": "e-Aasthi (ULBs Outside Bengaluru)",
        "name_kn": "ಇ-ಆಸ್ತಿ (ಬೆಂಗಳೂರು ಹೊರಗಿನ ನಗರಗಳು)",
        "url": "https://eaasthi.karnataka.gov.in",
    },
    {
        "name_en": "Local Government Directory (LGD)",
        "name_kn": "ಸ್ಥಳೀಯ ಸರ್ಕಾರಿ ಡೈರೆಕ್ಟರಿ (LGD)",
        "url": "https://lgdirectory.gov.in",
    },
    {
        "name_en": "e-Swathu & Panchatantra (Villages / GP)",
        "name_kn": "ಇ-ಸ್ವತ್ತು ಮತ್ತು ಪಂಚತಂತ್ರ (ಗ್ರಾಮ ಪಂಚಾಯತ್)",
        "url": "https://eswathu.karnataka.gov.in",
    },
]

# Official BBMP 8 Administrative Zones -> Wards -> Sub-Areas / Layouts
# Especially detailed for Yelahanka Zone (all 11 wards + 55+ sub-areas)
BBMP_ZONES = [
    {
        "id": "yelahanka",
        "name_en": "Yelahanka Zone",
        "name_kn": "ಯಲಹಂಕ ವಲಯ",
        "wards": [
            {
                "ward_no": 1,
                "ward_name": "Kempegowda Ward",
                "ward_name_kn": "ಕೆಂಪೇಗೌಡ ವಾರ್ಡ್",
                "sub_division": "Yelahanka Sub-Division",
                "tax_zone": "D",
                "lat": 13.1007,
                "lng": 77.5963,
                "sub_areas": [
                    "Yelahanka Old Town",
                    "Gandhi Nagar (Yelahanka)",
                    "Yelahanka Fort",
                    "Nehru Nagar",
                    "Yelahanka Kere Surroundings",
                    "Bangalore North University Area",
                    "Agrahara (Yelahanka)",
                    "Maruthi Nagar Old Town",
                ],
            },
            {
                "ward_no": 2,
                "ward_name": "Chowdeshwari Ward",
                "ward_name_kn": "ಚೌಡೇಶ್ವರಿ ವಾರ್ಡ್",
                "sub_division": "Yelahanka Sub-Division",
                "tax_zone": "D",
                "lat": 13.1085,
                "lng": 77.6140,
                "sub_areas": [
                    "Chowdeshwari Layout",
                    "Kogilu",
                    "Kogilu Cross",
                    "Venkatala",
                    "Maruthi Nagar",
                    "Srinivaspura",
                    "Judicial Layout Periphery",
                    "Kattigenahalli",
                ],
            },
            {
                "ward_no": 3,
                "ward_name": "Attur",
                "ward_name_kn": "ಅಟ್ಟೂರು",
                "sub_division": "Yelahanka Satellite Town Sub-Division",
                "tax_zone": "D",
                "lat": 13.0995,
                "lng": 77.5715,
                "sub_areas": [
                    "Attur Layout",
                    "Kenchenahalli (Yelahanka)",
                    "Turahalli",
                    "CRPF Campus Area",
                    "Nagenahalli",
                    "Chikkabommasandra",
                    "Veerasagara",
                ],
            },
            {
                "ward_no": 4,
                "ward_name": "Yelahanka Satellite Town",
                "ward_name_kn": "ಯಲಹಂಕ ಉಪನಗರ (ನ್ಯೂ ಟೌನ್)",
                "sub_division": "Yelahanka Satellite Town Sub-Division",
                "tax_zone": "D",
                "lat": 13.0968,
                "lng": 77.5845,
                "sub_areas": [
                    "Yelahanka New Town Sector A",
                    "Yelahanka New Town Sector B",
                    "Yelahanka New Town Sector C",
                    "Yelahanka New Town Sector D",
                    "KHB Colony",
                    "Rail Wheel Factory Quarters",
                    "Mother Dairy Circle",
                    "Dairy Farm Road",
                ],
            },
            {
                "ward_no": 5,
                "ward_name": "Jakkur",
                "ward_name_kn": "ಜಕ್ಕೂರು",
                "sub_division": "Byatarayanapura Sub-Division",
                "tax_zone": "D",
                "lat": 13.0785,
                "lng": 77.6062,
                "sub_areas": [
                    "Jakkur Layout",
                    "Jakkur Aerodrome",
                    "Jakkur Plantation",
                    "Srirampura (Jakkur)",
                    "Rachenahalli",
                    "Arkavathy Layout",
                    "Telecom Layout",
                ],
            },
            {
                "ward_no": 6,
                "ward_name": "Thanisandra",
                "ward_name_kn": "ಥಣಿಸಂದ್ರ",
                "sub_division": "Byatarayanapura Sub-Division",
                "tax_zone": "C",
                "lat": 13.0598,
                "lng": 77.6305,
                "sub_areas": [
                    "Thanisandra Main Road",
                    "Hegde Nagar",
                    "Shampura",
                    "Chokkanahalli",
                    "Saraipalya",
                    "Narayanapura",
                    "Rachenahalli Lake Area",
                ],
            },
            {
                "ward_no": 7,
                "ward_name": "Byatarayanapura",
                "ward_name_kn": "ಬ್ಯಾಟರಾಯನಪುರ",
                "sub_division": "Byatarayanapura Sub-Division",
                "tax_zone": "C",
                "lat": 13.0620,
                "lng": 77.5955,
                "sub_areas": [
                    "Byatarayanapura",
                    "Amruthahalli",
                    "Kempapura (Hebbal)",
                    "Hebbal Ring Road Stretch",
                    "Dasarahalli Main Rd (Hebbal)",
                    "Coffee Board Layout",
                ],
            },
            {
                "ward_no": 8,
                "ward_name": "Kodigehalli",
                "ward_name_kn": "ಕೊಡಿಗೆಹಳ್ಳಿ",
                "sub_division": "Byatarayanapura Sub-Division",
                "tax_zone": "C",
                "lat": 13.0595,
                "lng": 77.5750,
                "sub_areas": [
                    "Kodigehalli",
                    "Sahakaranagar",
                    "Tatanagar",
                    "Fathima Nagar",
                    "Devi Nagar",
                    "Bhadrappa Layout",
                    "Canara Bank Layout",
                ],
            },
            {
                "ward_no": 9,
                "ward_name": "Vidyaranyapura",
                "ward_name_kn": "ವಿದ್ಯಾರಣ್ಯಪುರ",
                "sub_division": "Vidyaranyapura Sub-Division",
                "tax_zone": "C",
                "lat": 13.0762,
                "lng": 77.5582,
                "sub_areas": [
                    "Vidyaranyapura",
                    "HMT Layout",
                    "BEL Layout",
                    "Doddabettahalli",
                    "Singapura",
                    "Narasipura",
                    "Sapthagiri Layout",
                ],
            },
            {
                "ward_no": 10,
                "ward_name": "Dodda Bommasandra",
                "ward_name_kn": "ದೊಡ್ಡಬೊಮ್ಮಸಂದ್ರ",
                "sub_division": "Vidyaranyapura Sub-Division",
                "tax_zone": "C",
                "lat": 13.0580,
                "lng": 77.5620,
                "sub_areas": [
                    "Doddabommasandra",
                    "MS Palya",
                    "Nanjappa Layout",
                    "Chamundeshwari Layout",
                    "Tindlu",
                    "Ramachandrapura",
                ],
            },
            {
                "ward_no": 11,
                "ward_name": "Kuvempunagar",
                "ward_name_kn": "ಕುವೆಂಪುನಗರ (ಉತ್ತರ)",
                "sub_division": "Vidyaranyapura Sub-Division",
                "tax_zone": "C",
                "lat": 13.0470,
                "lng": 77.5680,
                "sub_areas": [
                    "Kuvempunagar North",
                    "Lottegollahalli",
                    "Sanjaynagar Extension",
                    "Nagashettyhalli Border",
                    "RMV 2nd Stage Periphery",
                ],
            },
        ],
    },
    {
        "id": "east",
        "name_en": "East Zone",
        "name_kn": "ಪೂರ್ವ ವಲಯ",
        "wards": [
            {
                "ward_no": 80,
                "ward_name": "Hoysala Nagar (Indiranagar)",
                "ward_name_kn": "ಹೊಯ್ಸಳ ನಗರ (ಇಂದಿರಾನಗರ)",
                "sub_division": "CV Raman Nagar Sub-Division",
                "tax_zone": "A",
                "lat": 12.9719,
                "lng": 77.6412,
                "sub_areas": ["Indiranagar 1st Stage", "Indiranagar 2nd Stage", "HAL 2nd Stage", "100 Feet Road", "12th Main Indiranagar", "CMH Road", "Hoysala Nagar"],
            },
            {
                "ward_no": 90,
                "ward_name": "Ulsoor (Halasuru)",
                "ward_name_kn": "ಹಲಸೂರು",
                "sub_division": "Shanthinagar Sub-Division",
                "tax_zone": "A",
                "lat": 12.9817,
                "lng": 77.6285,
                "sub_areas": ["Ulsoor", "Halasuru Lake Area", "Cambridge Layout", "Someshwarapura", "Murphy Town", "Jogupalya"],
            },
            {
                "ward_no": 92,
                "ward_name": "Shivajinagar",
                "ward_name_kn": "ಶಿವಾಜಿನಗರ",
                "sub_division": "Shivajinagar Sub-Division",
                "tax_zone": "A",
                "lat": 12.9857,
                "lng": 77.6057,
                "sub_areas": ["Shivajinagar", "Commercial Street", "Infantry Road", "Tasker Town", "Bowring Hospital Area"],
            },
            {
                "ward_no": 111,
                "ward_name": "Shanthala Nagar (MG Road)",
                "ward_name_kn": "ಶಾಂತಲಾ ನಗರ (ಎಂಜಿ ರಸ್ತೆ)",
                "sub_division": "Shanthinagar Sub-Division",
                "tax_zone": "A",
                "lat": 12.9756,
                "lng": 77.6066,
                "sub_areas": ["MG Road", "Brigade Road", "Church Street", "Ashok Nagar", "Residency Road", "Richmond Circle"],
            },
            {
                "ward_no": 112,
                "ward_name": "Domlur",
                "ward_name_kn": "ದೊಮ್ಮಲೂರು",
                "sub_division": "Shanthinagar Sub-Division",
                "tax_zone": "A",
                "lat": 12.9609,
                "lng": 77.6387,
                "sub_areas": ["Domlur Layout", "Domlur 2nd Stage", "EGL Surroundings", "Amarjyothi Layout", "Kodihalli Border"],
            },
            {
                "ward_no": 27,
                "ward_name": "Banaswadi",
                "ward_name_kn": "ಬಾಣಸವಾಡಿ",
                "sub_division": "Sarvagnanagar Sub-Division",
                "tax_zone": "C",
                "lat": 13.0142,
                "lng": 77.6519,
                "sub_areas": ["Banaswadi", "HRBR Layout", "Kalyan Nagar", "Kammanahalli", "OMBR Layout", "Chikka Banaswadi"],
            },
            {
                "ward_no": 78,
                "ward_name": "Pulikeshinagar (Frazer Town)",
                "ward_name_kn": "ಪುಲಿಕೇಶಿನಗರ (ಫ್ರೇಜರ್ ಟೌನ್)",
                "sub_division": "Pulikeshinagar Sub-Division",
                "tax_zone": "B",
                "lat": 12.9968,
                "lng": 77.6143,
                "sub_areas": ["Frazer Town", "Cox Town", "Richards Town", "Benson Town", "Mosque Road", "Cooke Town"],
            },
            {
                "ward_no": 21,
                "ward_name": "Hebbal",
                "ward_name_kn": "ಹೆಬ್ಬಾಳ",
                "sub_division": "Hebbal Sub-Division",
                "tax_zone": "C",
                "lat": 13.0358,
                "lng": 77.5970,
                "sub_areas": ["Hebbal", "Hebbal Kempapura", "Manyata Tech Park Area", "Anandnagar", "Gangenahalli", "Nagavara"],
            },
        ],
    },
    {
        "id": "mahadevapura",
        "name_en": "Mahadevapura Zone",
        "name_kn": "ಮಹದೇವಪುರ ವಲಯ",
        "wards": [
            {
                "ward_no": 52,
                "ward_name": "K.R. Puram",
                "ward_name_kn": "ಕೆ.ಆರ್. ಪುರಂ",
                "sub_division": "KR Puram Sub-Division",
                "tax_zone": "D",
                "lat": 13.0075,
                "lng": 77.6959,
                "sub_areas": ["KR Puram", "Tin Factory", "Devasandra", "Bhattarahalli", "Ramamurthy Nagar", "TC Palya"],
            },
            {
                "ward_no": 54,
                "ward_name": "Hoodi",
                "ward_name_kn": "ಹೂಡಿ",
                "sub_division": "Mahadevapura Sub-Division",
                "tax_zone": "C",
                "lat": 12.9916,
                "lng": 77.7159,
                "sub_areas": ["Hoodi", "Hoodi Circle", "Seetharampalya", "Rajapalya", "ITPL Back Gate", "Graphite India Rd"],
            },
            {
                "ward_no": 82,
                "ward_name": "Garudachar Palya",
                "ward_name_kn": "ಗರುಡಾಚಾರ್ ಪಾಳ್ಯ",
                "sub_division": "Mahadevapura Sub-Division",
                "tax_zone": "C",
                "lat": 12.9922,
                "lng": 77.7010,
                "sub_areas": ["Garudacharpalya", "Mahadevapura", "RHB Colony", "Singayyanapalya"],
            },
            {
                "ward_no": 83,
                "ward_name": "Kadugodi",
                "ward_name_kn": "ಕಾಡುಗೋಡಿ",
                "sub_division": "Whitefield Sub-Division",
                "tax_zone": "C",
                "lat": 12.9990,
                "lng": 77.7600,
                "sub_areas": ["Kadugodi", "Hope Farm Junction", "Belathur", "Channasandra", "Sadaramangala"],
            },
            {
                "ward_no": 84,
                "ward_name": "Hagadur (Whitefield)",
                "ward_name_kn": "ಹಗದೂರು (ವೈಟ್‌ಫೀಲ್ಡ್)",
                "sub_division": "Whitefield Sub-Division",
                "tax_zone": "C",
                "lat": 12.9698,
                "lng": 77.7499,
                "sub_areas": ["Whitefield", "ITPL Main Road", "ECC Road", "Nallurhalli", "Hagadur", "Immadihalli"],
            },
            {
                "ward_no": 85,
                "ward_name": "Doddanekkundi (Brookefield)",
                "ward_name_kn": "ದೊಡ್ಡನೆಕ್ಕುಂದಿ (ಬ್ರೂಕ್‌ಫೀಲ್ಡ್)",
                "sub_division": "Mahadevapura Sub-Division",
                "tax_zone": "C",
                "lat": 12.9652,
                "lng": 77.7176,
                "sub_areas": ["Brookefield", "AECS Layout", "Kundalahalli", "Doddanekkundi", "BEML Layout", "Karthik Nagar"],
            },
            {
                "ward_no": 86,
                "ward_name": "Marathahalli",
                "ward_name_kn": "ಮಾರತ್ತಹಳ್ಳಿ",
                "sub_division": "Mahadevapura Sub-Division",
                "tax_zone": "C",
                "lat": 12.9591,
                "lng": 77.6974,
                "sub_areas": ["Marathahalli", "Spice Garden", "Munnekollal", "Chinnappanahalli", "Aswath Nagar"],
            },
            {
                "ward_no": 149,
                "ward_name": "Varthur",
                "ward_name_kn": "ವರ್ತೂರು",
                "sub_division": "Whitefield Sub-Division",
                "tax_zone": "D",
                "lat": 12.9400,
                "lng": 77.7470,
                "sub_areas": ["Varthur", "Balagere", "Panathur", "Gunjur", "Sorahunase"],
            },
            {
                "ward_no": 150,
                "ward_name": "Bellandur",
                "ward_name_kn": "ಬೆಳ್ಳಂದೂರು",
                "sub_division": "Mahadevapura Sub-Division",
                "tax_zone": "C",
                "lat": 12.9259,
                "lng": 77.6762,
                "sub_areas": ["Bellandur", "Green Glen Layout", "Ibbalur", "Haralur", "Kaikondrahalli", "Kasavanahalli", "Sarjapur Road"],
            },
        ],
    },
    {
        "id": "south",
        "name_en": "South Zone",
        "name_kn": "ದಕ್ಷಿಣ ವಲಯ",
        "wards": [
            {
                "ward_no": 151,
                "ward_name": "Koramangala",
                "ward_name_kn": "ಕೋರಮಂಗಲ",
                "sub_division": "Koramangala Sub-Division",
                "tax_zone": "A",
                "lat": 12.9352,
                "lng": 77.6245,
                "sub_areas": ["Koramangala 1st Block", "Koramangala 3rd Block", "Koramangala 4th Block", "Koramangala 6th Block", "National Games Village", "Sony World Signal", "Ejipura"],
            },
            {
                "ward_no": 154,
                "ward_name": "Basavanagudi",
                "ward_name_kn": "ಬಸವನಗುಡಿ",
                "sub_division": "Basavanagudi Sub-Division",
                "tax_zone": "B",
                "lat": 12.9406,
                "lng": 77.5738,
                "sub_areas": ["Basavanagudi", "Gandhi Bazaar", "DVG Road", "Bull Temple Road", "NR Colony", "Shankarapuram"],
            },
            {
                "ward_no": 162,
                "ward_name": "Banashankari",
                "ward_name_kn": "ಬನಶಂಕರಿ",
                "sub_division": "Banashankari Sub-Division",
                "tax_zone": "C",
                "lat": 12.9255,
                "lng": 77.5468,
                "sub_areas": ["Banashankari 1st Stage", "Banashankari 2nd Stage", "Banashankari 3rd Stage", "Katriguppe", "Padmanabhanagar", "Hosakerehalli"],
            },
            {
                "ward_no": 168,
                "ward_name": "Pattabhiram Nagar (Jayanagar)",
                "ward_name_kn": "ಪಟ್ಟಾಭಿರಾಮ ನಗರ (ಜಯನಗರ)",
                "sub_division": "Jayanagar Sub-Division",
                "tax_zone": "B",
                "lat": 12.9250,
                "lng": 77.5938,
                "sub_areas": ["Jayanagar 1st Block", "Jayanagar 3rd Block", "Jayanagar 4th Block", "Jayanagar 5th Block", "Jayanagar 9th Block", "South End Circle", "Tilak Nagar"],
            },
            {
                "ward_no": 176,
                "ward_name": "BTM Layout",
                "ward_name_kn": "ಬಿಟಿಎಂ ಲೇಔಟ್",
                "sub_division": "BTM Sub-Division",
                "tax_zone": "B",
                "lat": 12.9166,
                "lng": 77.6101,
                "sub_areas": ["BTM 1st Stage", "BTM 2nd Stage", "Madiwala", "Silk Board", "Tavarekere", "Udupi Garden"],
            },
            {
                "ward_no": 178,
                "ward_name": "J.P. Nagar",
                "ward_name_kn": "ಜೆ.ಪಿ. ನಗರ",
                "sub_division": "JP Nagar Sub-Division",
                "tax_zone": "B",
                "lat": 12.9063,
                "lng": 77.5857,
                "sub_areas": ["JP Nagar 1st Phase", "JP Nagar 2nd Phase", "JP Nagar 5th Phase", "JP Nagar 7th Phase", "Sarakki", "Puttenahalli"],
            },
        ],
    },
    {
        "id": "west",
        "name_en": "West Zone",
        "name_kn": "ಪಶ್ಚಿಮ ವಲಯ",
        "wards": [
            {
                "ward_no": 35,
                "ward_name": "Aramane Nagara (Sadashivanagar)",
                "ward_name_kn": "ಅರಮನೆ ನಗರ (ಸದಾಶಿವನಗರ)",
                "sub_division": "Malleshwaram Sub-Division",
                "tax_zone": "A",
                "lat": 13.0068,
                "lng": 77.5813,
                "sub_areas": ["Sadashivanagar", "Sankey Tank Area", "RMV Extension", "Armane Nagar", "Palace Guttahalli"],
            },
            {
                "ward_no": 45,
                "ward_name": "Malleshwaram",
                "ward_name_kn": "ಮಲ್ಲೇಶ್ವರಂ",
                "sub_division": "Malleshwaram Sub-Division",
                "tax_zone": "B",
                "lat": 13.0031,
                "lng": 77.5643,
                "sub_areas": ["Malleshwaram 8th Cross", "Margosa Road", "Sampige Road", "Kadu Malleshwara", "Gayathri Nagar", "Subramanya Nagar"],
            },
            {
                "ward_no": 99,
                "ward_name": "Rajajinagar",
                "ward_name_kn": "ರಾಜಾಜಿನಗರ",
                "sub_division": "Rajajinagar Sub-Division",
                "tax_zone": "B",
                "lat": 12.9982,
                "lng": 77.5530,
                "sub_areas": ["Rajajinagar 1st Block", "Rajajinagar 2nd Block", "Rajajinagar 4th Block", "Prakash Nagar", "Dr Rajkumar Road", "Srirammandir"],
            },
            {
                "ward_no": 123,
                "ward_name": "Vijayanagar",
                "ward_name_kn": "ವಿಜಯನಗರ",
                "sub_division": "Vijayanagar Sub-Division",
                "tax_zone": "C",
                "lat": 12.9719,
                "lng": 77.5300,
                "sub_areas": ["Vijayanagar", "RPC Layout", "Attiguppe", "Chandra Layout", "Hampinagar", "Chord Road"],
            },
        ],
    },
    {
        "id": "bommanahalli",
        "name_en": "Bommanahalli Zone",
        "name_kn": "ಬೊಮ್ಮನಹಳ್ಳಿ ವಲಯ",
        "wards": [
            {
                "ward_no": 174,
                "ward_name": "HSR Layout",
                "ward_name_kn": "ಎಚ್‌ಎಸ್‌ಆರ್ ಲೇಔಟ್",
                "sub_division": "Bommanahalli Sub-Division",
                "tax_zone": "B",
                "lat": 12.9121,
                "lng": 77.6446,
                "sub_areas": ["HSR Sector 1", "HSR Sector 2", "HSR Sector 3", "HSR Sector 4", "HSR Sector 6", "HSR Sector 7", "Agara", "Jakkasandra"],
            },
            {
                "ward_no": 175,
                "ward_name": "Bommanahalli",
                "ward_name_kn": "ಬೊಮ್ಮನಹಳ್ಳಿ",
                "sub_division": "Bommanahalli Sub-Division",
                "tax_zone": "E",
                "lat": 12.9010,
                "lng": 77.6252,
                "sub_areas": ["Bommanahalli", "Hongasandra", "Rupena Agrahara", "Virat Nagar", "Begur Road"],
            },
            {
                "ward_no": 188,
                "ward_name": "Bilekahalli & Hulimavu",
                "ward_name_kn": "ಬಿಳೇಕಹಳ್ಳಿ ಮತ್ತು ಹುಳಿಮಾವು",
                "sub_division": "Arakere Sub-Division",
                "tax_zone": "D",
                "lat": 12.8850,
                "lng": 77.6050,
                "sub_areas": ["Bilekahalli", "Arakere", "Hulimavu", "Bannerghatta Road", "Arekere MICO Layout"],
            },
            {
                "ward_no": 191,
                "ward_name": "Singasandra (Electronic City)",
                "ward_name_kn": "ಸಿಂಗಸಂದ್ರ (ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ)",
                "sub_division": "Begur Sub-Division",
                "tax_zone": "D",
                "lat": 12.8452,
                "lng": 77.6602,
                "sub_areas": ["Electronic City Phase 1", "Electronic City Phase 2", "Singasandra", "Kudlu Gate", "Neeladri Nagar", "Hosur Road"],
            },
        ],
    },
    {
        "id": "dasarahalli",
        "name_en": "Dasarahalli Zone",
        "name_kn": "ದಾಸರಹಳ್ಳಿ ವಲಯ",
        "wards": [
            {
                "ward_no": 12,
                "ward_name": "Shettihalli",
                "ward_name_kn": "ಶೆಟ್ಟಿಹಳ್ಳಿ",
                "sub_division": "Dasarahalli Sub-Division",
                "tax_zone": "D",
                "lat": 13.0580,
                "lng": 77.5230,
                "sub_areas": ["Shettihalli", "Abbigere", "Kammagondanahalli", "Mallasandra Border"],
            },
            {
                "ward_no": 13,
                "ward_name": "Mallasandra",
                "ward_name_kn": "ಮಲ್ಲಸಂದ್ರ",
                "sub_division": "Dasarahalli Sub-Division",
                "tax_zone": "D",
                "lat": 13.0460,
                "lng": 77.5150,
                "sub_areas": ["Mallasandra", "T. Dasarahalli North", "HESARAGHATTA Rd"],
            },
            {
                "ward_no": 14,
                "ward_name": "Bagalagunte",
                "ward_name_kn": "ಬಾಗಲಗುಂಟೆ",
                "sub_division": "Dasarahalli Sub-Division",
                "tax_zone": "D",
                "lat": 13.0475,
                "lng": 77.5030,
                "sub_areas": ["Bagalagunte", "MEI Layout", "Nagasandra", "Defence Colony"],
            },
            {
                "ward_no": 15,
                "ward_name": "T. Dasarahalli",
                "ward_name_kn": "ಟಿ. ದಾಸರಹಳ್ಳಿ",
                "sub_division": "Dasarahalli Sub-Division",
                "tax_zone": "D",
                "lat": 13.0432,
                "lng": 77.5130,
                "sub_areas": ["T. Dasarahalli", "Chokkasandra", "Peenya 1st Stage", "Jalahalli Cross"],
            },
            {
                "ward_no": 41,
                "ward_name": "Peenya Industrial Area",
                "ward_name_kn": "ಪೀಣ್ಯ ಕೈಗಾರಿಕಾ ಪ್ರದೇಶ",
                "sub_division": "Peenya Sub-Division",
                "tax_zone": "D",
                "lat": 13.0285,
                "lng": 77.5197,
                "sub_areas": ["Peenya Industrial Area", "Hegganahalli", "Laggere", "Yeshwanthpur Border"],
            },
        ],
    },
    {
        "id": "rr_nagar",
        "name_en": "Rajarajeshwari Nagar Zone",
        "name_kn": "ರಾಜರಾಜೇಶ್ವರಿ ನಗರ ವಲಯ",
        "wards": [
            {
                "ward_no": 37,
                "ward_name": "Yeshwanthpur",
                "ward_name_kn": "ಯಶವಂತಪುರ",
                "sub_division": "Yeshwanthpur Sub-Division",
                "tax_zone": "B",
                "lat": 13.0285,
                "lng": 77.5406,
                "sub_areas": ["Yeshwanthpur", "Mathikere", "Gokula", "Triveni Road", "RMC Yard"],
            },
            {
                "ward_no": 159,
                "ward_name": "Kengeri",
                "ward_name_kn": "ಕೆಂಗೇರಿ",
                "sub_division": "Kengeri Sub-Division",
                "tax_zone": "E",
                "lat": 12.9177,
                "lng": 77.4833,
                "sub_areas": ["Kengeri", "Kengeri Satellite Town", "Mysore Road", "Ullal", "Kommaghatta", "Hemmigepura"],
            },
            {
                "ward_no": 160,
                "ward_name": "Rajarajeshwari Nagar",
                "ward_name_kn": "ರಾಜರಾಜೇಶ್ವರಿ ನಗರ",
                "sub_division": "RR Nagar Sub-Division",
                "tax_zone": "D",
                "lat": 12.9141,
                "lng": 77.5205,
                "sub_areas": ["RR Nagar", "Ideal Homes Township", "BEML Layout RR Nagar", "Pattanagere", "Jnana Bharathi", "Uttarahalli"],
            },
        ],
    },
]

# Karnataka Districts -> City Corporations, CMCs, TMCs & Town Panchayats (small towns)
KARNATAKA_ULBS = {
    "Bengaluru Rural": {
        "City Corporation": [],
        "CMC": ["Doddaballapura", "Hoskote", "Nelamangala"],
        "TMC": ["Devanahalli", "Vijayapura"],
        "Town Panchayat": ["Bashettihalli"],
    },
    "Mysuru": {
        "City Corporation": ["Mysuru City Corporation (MCC)"],
        "CMC": ["Hunsur", "Nanjangud", "Hootagalli"],
        "TMC": ["K.R. Nagar", "T. Narasipura", "Bannur", "H.D. Kote", "Periyapatna"],
        "Town Panchayat": ["Bogadi", "Rammahanahalli", "Srirampura", "Kadakola", "Saragur"],
    },
    "Dakshina Kannada": {
        "City Corporation": ["Mangaluru City Corporation"],
        "CMC": ["Ullal", "Puttur"],
        "TMC": ["Moodabidri", "Bantwal", "Someshwara"],
        "Town Panchayat": ["Mulki", "Kotekar", "Vittla", "Belthangady", "Sullia", "Kadaba", "Bajpe", "Kinnigoli"],
    },
    "Tumakuru": {
        "City Corporation": ["Tumakuru City Corporation"],
        "CMC": ["Sira", "Tiptur"],
        "TMC": ["Madhugiri", "Chikkanayakanahalli", "Kunigal", "Pavagada"],
        "Town Panchayat": ["Gubbi", "Koratagere", "Turuvekere", "Huliyaru"],
    },
    "Udupi": {
        "City Corporation": [],
        "CMC": ["Udupi"],
        "TMC": ["Kundapura", "Karkala", "Kaup"],
        "Town Panchayat": ["Saligrama", "Byndoor"],
    },
    "Hassan": {
        "City Corporation": [],
        "CMC": ["Hassan", "Arasikere"],
        "TMC": ["Belur", "Channarayapatna", "Holenarasipura", "Sakleshpura"],
        "Town Panchayat": ["Alur", "Arkalgud"],
    },
    "Shivamogga": {
        "City Corporation": ["Shivamogga City Corporation"],
        "CMC": ["Sagara", "Bhadravathi"],
        "TMC": [],
        "Town Panchayat": ["Shikaripura", "Tirthahalli", "Soraba", "Hosanagara", "Holehonnuru"],
    },
    "Mandya": {
        "City Corporation": [],
        "CMC": ["Mandya"],
        "TMC": ["Maddur", "Malavalli", "Srirangapatna", "Krishnarajapete", "Pandavapura", "Nagamangala"],
        "Town Panchayat": ["Belluru"],
    },
    "Uttara Kannada": {
        "City Corporation": [],
        "CMC": ["Karwar", "Sirsi", "Dandeli"],
        "TMC": ["Bhatkal", "Kumta"],
        "Town Panchayat": ["Ankola", "Haliyal", "Honnavar", "Jali", "Mundgod"],
    },
    "Bagalkot": {
        "City Corporation": [],
        "CMC": ["Bagalkot", "Jamkhandi", "Rabkavi Banhatti", "Ilkal"],
        "TMC": ["Mahalingpur", "Terdal", "Mudhol", "Badami", "Guledgudda"],
        "Town Panchayat": ["Bilgi", "Kerur", "Hungund"],
    },
    "Other Major Corporations": {
        "City Corporation": [
            "Hubballi-Dharwad Municipal Corporation",
            "Belagavi City Corporation",
            "Kalaburagi City Corporation",
            "Ballari City Corporation",
            "Davanagere City Corporation",
            "Vijayapura City Corporation",
        ],
        "CMC": [],
        "TMC": [],
        "Town Panchayat": [],
    },
}


def search_wards_and_subareas(query: str) -> dict:
    """
    Searches BBMP zones, ward names, ward numbers, sub-areas, AND Karnataka
    districts/small towns (ULBs) for instant matching.
    """
    q = (query or "").strip().lower()
    if not q:
        return {"zones": [], "wards": [], "towns": []}

    matched_zones = []
    matched_wards = []

    for z in BBMP_ZONES:
        zone_hit = q in z["name_en"].lower() or q in z["name_kn"].lower() or q in z["id"]
        if zone_hit:
            matched_zones.append({"id": z["id"], "name_en": z["name_en"], "name_kn": z["name_kn"], "wards": z["wards"]})
        for w in z["wards"]:
            in_sub = [sa for sa in w["sub_areas"] if q in sa.lower()]
            ward_hit = (
                q in w["ward_name"].lower()
                or q in w["ward_name_kn"].lower()
                or q == str(w["ward_no"])
                or q == f"ward {w['ward_no']}"
                or bool(in_sub)
                or zone_hit
            )
            if ward_hit:
                matched_wards.append({
                    **w,
                    "admin_zone_id": z["id"],
                    "admin_zone_en": z["name_en"],
                    "admin_zone_kn": z["name_kn"],
                    "matched_sub_areas": in_sub or w["sub_areas"][:4],
                })

    matched_towns = []
    for dist, cats in KARNATAKA_ULBS.items():
        for ulb_type, towns in cats.items():
            for town in towns:
                if q in town.lower() or q in dist.lower():
                    matched_towns.append({"district": dist, "type": ulb_type, "town": town})

    return {
        "zones": matched_zones,
        "wards": matched_wards[:20],
        "towns": matched_towns[:20],
    }


def get_zone_by_id(zone_id: str):
    for z in BBMP_ZONES:
        if z["id"] == zone_id:
            return z
    return None
