"""
@Author  : Yuqi Liang 梁彧祺
@File    : global_south_countries.py
@Time    : 20/02/2026 08:31
@Desc    : 
Global South country definitions (BISA classification).

Single source of truth for the project. Aligns with the British International
Studies Association (BISA) Global South list (UN Finance Center for South-South
Cooperation, with Turkey and Mexico). Update this file only; other notebooks and scripts
and scripts should import from here.

Usage:
    from global_south_countries import (
        GLOBAL_SOUTH_COUNTRY_CODES,
        GLOBAL_SOUTH_COUNTRY_NAMES,
        AFRICAN_COUNTRY_NAMES,
        ...
    )
"""

# African country codes (ISO 3166-1 alpha-2)
# Note: Western Sahara (EH) is not included as it is not universally recognized.
AFRICAN_COUNTRY_CODES = {
    'DZ',  # Algeria
    'AO',  # Angola
    'BJ',  # Benin
    'BW',  # Botswana
    'BF',  # Burkina Faso
    'BI',  # Burundi
    'CV',  # Cape Verde
    'CM',  # Cameroon
    'CF',  # Central African Republic
    'TD',  # Chad
    'KM',  # Comoros
    'CG',  # Republic of the Congo
    'CD',  # Democratic Republic of the Congo
    'CI',  # Côte d'Ivoire
    'DJ',  # Djibouti
    'EG',  # Egypt
    'GQ',  # Equatorial Guinea
    'ER',  # Eritrea
    'SZ',  # Eswatini
    'ET',  # Ethiopia
    'GA',  # Gabon
    'GM',  # Gambia
    'GH',  # Ghana
    'GN',  # Guinea
    'GW',  # Guinea-Bissau
    'KE',  # Kenya
    'LS',  # Lesotho
    'LR',  # Liberia
    'LY',  # Libya
    'MG',  # Madagascar
    'MW',  # Malawi
    'ML',  # Mali
    'MR',  # Mauritania
    'MU',  # Mauritius
    'MA',  # Morocco
    'MZ',  # Mozambique
    'NA',  # Namibia
    'NE',  # Niger
    'NG',  # Nigeria
    'RW',  # Rwanda
    'ST',  # São Tomé and Príncipe
    'SN',  # Senegal
    'SC',  # Seychelles
    'SL',  # Sierra Leone
    'SO',  # Somalia
    'ZA',  # South Africa
    'SS',  # South Sudan
    'SD',  # Sudan
    'TZ',  # Tanzania
    'TG',  # Togo
    'TN',  # Tunisia
    'UG',  # Uganda
    'ZM',  # Zambia
    'ZW',  # Zimbabwe
}

AFRICAN_COUNTRY_NAMES = {
    'Algeria', 'Angola', 'Benin', 'Botswana', 'Burkina Faso', 'Burundi',
    'Cape Verde', 'Cameroon', 'Central African Republic', 'Chad', 'Comoros',
    'Congo', 'Democratic Republic of the Congo', "Côte d'Ivoire", 'Ivory Coast',
    'Djibouti', 'Egypt', 'Equatorial Guinea', 'Eritrea', 'Eswatini', 'Swaziland',
    'Ethiopia', 'Gabon', 'Gambia', 'Ghana', 'Guinea', 'Guinea-Bissau',
    'Kenya', 'Lesotho', 'Liberia', 'Libya', 'Madagascar', 'Malawi', 'Mali',
    'Mauritania', 'Mauritius', 'Morocco', 'Mozambique', 'Namibia', 'Niger',
    'Nigeria', 'Rwanda', 'São Tomé and Príncipe', 'Senegal', 'Seychelles',
    'Sierra Leone', 'Somalia', 'South Africa', 'South Sudan', 'Sudan',
    'Tanzania', 'Togo', 'Tunisia', 'Uganda', 'Zambia', 'Zimbabwe'
}

# Latin American and Caribbean
LATIN_AMERICA_COUNTRY_CODES = {
    'AR',  # Argentina
    'BO',  # Bolivia
    'BR',  # Brazil
    'CL',  # Chile
    'CO',  # Colombia
    'CR',  # Costa Rica
    'CU',  # Cuba
    'DO',  # Dominican Republic
    'EC',  # Ecuador
    'SV',  # El Salvador
    'GT',  # Guatemala
    'HT',  # Haiti
    'HN',  # Honduras
    'JM',  # Jamaica
    'MX',  # Mexico
    'NI',  # Nicaragua
    'PA',  # Panama
    'PY',  # Paraguay
    'PE',  # Peru
    'PR',  # Puerto Rico
    'TT',  # Trinidad and Tobago
    'UY',  # Uruguay
    'VE',  # Venezuela
    'BZ',  # Belize
    'GY',  # Guyana
    'SR',  # Suriname
    'BB',  # Barbados
    'BS',  # Bahamas
    'GD',  # Grenada
    'LC',  # Saint Lucia
    'VC',  # Saint Vincent and the Grenadines
    'AG',  # Antigua and Barbuda
    'DM',  # Dominica
    'KN',  # Saint Kitts and Nevis
}

LATIN_AMERICA_COUNTRY_NAMES = {
    'Argentina', 'Bolivia', 'Brazil', 'Chile', 'Colombia', 'Costa Rica',
    'Cuba', 'Dominican Republic', 'Ecuador', 'El Salvador', 'Guatemala',
    'Haiti', 'Honduras', 'Jamaica', 'Mexico', 'Nicaragua', 'Panama',
    'Paraguay', 'Peru', 'Puerto Rico', 'Trinidad and Tobago', 'Uruguay',
    'Venezuela', 'Belize', 'Guyana', 'Suriname', 'Barbados', 'Bahamas',
    'Grenada', 'Saint Lucia', 'Saint Vincent and the Grenadines',
    'Antigua and Barbuda', 'Dominica', 'Saint Kitts and Nevis'
}

# Asian and Eurasian developing (excludes Japan, South Korea, Singapore, Israel)
EURASIAN_DEVELOPING_COUNTRY_CODES = {
    'AF',  # Afghanistan
    'BD',  # Bangladesh
    'BT',  # Bhutan
    'KH',  # Cambodia
    'CN',  # China
    'IN',  # India
    'ID',  # Indonesia
    'IR',  # Iran
    'IQ',  # Iraq
    'JO',  # Jordan
    'LA',  # Laos
    'LB',  # Lebanon
    'MY',  # Malaysia
    'MV',  # Maldives
    'MM',  # Myanmar
    'NP',  # Nepal
    'PK',  # Pakistan
    'PH',  # Philippines
    'LK',  # Sri Lanka
    'SY',  # Syria
    'TH',  # Thailand
    'TL',  # Timor-Leste
    'VN',  # Vietnam
    'YE',  # Yemen
    'PS',  # Palestine
    'BN',  # Brunei
    'KP',  # North Korea
    'KZ',  # Kazakhstan
    'KG',  # Kyrgyzstan
    'TJ',  # Tajikistan
    'TM',  # Turkmenistan
    'UZ',  # Uzbekistan
    'MN',  # Mongolia
    'BH',  # Bahrain
    'OM',  # Oman
    'SA',  # Saudi Arabia
    'AM',  # Armenia
    'AZ',  # Azerbaijan
    'GE',  # Georgia
    'AL',  # Albania
    'BA',  # Bosnia and Herzegovina
    'ME',  # Montenegro
    'MK',  # North Macedonia
    'RS',  # Serbia
    'TR',  # Turkey
    'XK',  # Kosovo
}

EURASIAN_DEVELOPING_COUNTRY_NAMES = {
    'Afghanistan', 'Bangladesh', 'Bhutan', 'Cambodia', 'China', 'India',
    'Indonesia', 'Iran', 'Iraq', 'Jordan', 'Kazakhstan',
    'Kyrgyzstan', 'Laos', 'Lebanon', 'Malaysia', 'Maldives', 'Mongolia',
    'Myanmar', 'Nepal', 'Oman', 'Pakistan', 'Philippines',
    'Saudi Arabia', 'Sri Lanka', 'Syria', 'Tajikistan', 'Thailand',
    'Timor-Leste', 'Turkmenistan', 'Uzbekistan',
    'Vietnam', 'Yemen', 'Armenia', 'Azerbaijan', 'Georgia', 'Palestine',
    'Brunei', 'Bosnia and Herzegovina', 'Albania', 'North Macedonia',
    'Serbia', 'Montenegro', 'Kosovo', 'Bahrain', 'North Korea',
    'Turkey', "Democratic People's Republic of Korea"
}

# Backward compatibility
ASIAN_DEVELOPING_COUNTRY_CODES = EURASIAN_DEVELOPING_COUNTRY_CODES
ASIAN_DEVELOPING_COUNTRY_NAMES = EURASIAN_DEVELOPING_COUNTRY_NAMES

# Oceania developing (excluding Australia, New Zealand)
OCEANIA_DEVELOPING_COUNTRY_CODES = {
    'FJ',  # Fiji
    'PG',  # Papua New Guinea
    'SB',  # Solomon Islands
    'VU',  # Vanuatu
    'WS',  # Samoa
    'TO',  # Tonga
    'FM',  # Micronesia
    'MH',  # Marshall Islands
    'PW',  # Palau
    'KI',  # Kiribati
    'TV',  # Tuvalu
    'NR',  # Nauru
}

OCEANIA_DEVELOPING_COUNTRY_NAMES = {
    'Fiji', 'Papua New Guinea', 'Solomon Islands', 'Vanuatu', 'Samoa',
    'Tonga', 'Micronesia', 'Marshall Islands', 'Palau', 'Kiribati',
    'Tuvalu', 'Nauru'
}

# Combined Global South
GLOBAL_SOUTH_COUNTRY_CODES = (
    AFRICAN_COUNTRY_CODES
    | LATIN_AMERICA_COUNTRY_CODES
    | EURASIAN_DEVELOPING_COUNTRY_CODES
    | OCEANIA_DEVELOPING_COUNTRY_CODES
)

GLOBAL_SOUTH_COUNTRY_NAMES = (
    AFRICAN_COUNTRY_NAMES
    | LATIN_AMERICA_COUNTRY_NAMES
    | EURASIAN_DEVELOPING_COUNTRY_NAMES
    | OCEANIA_DEVELOPING_COUNTRY_NAMES
)
