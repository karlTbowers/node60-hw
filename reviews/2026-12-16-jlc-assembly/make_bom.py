"""Draft BOM for a JLC-assembled Node60 prototype (observed 2026-12-16).

Reads the schematic's grouped BOM (kicad-cli) and writes jlc_bom_draft.csv:
one line per production part number, with how the prototype gets it.
JLC figures (LCSC code, stock, unit price) were read from jlcpcb.com/parts
on 2026-12-16; DigiKey stock from ../2026-12-09-pre-order/bom-stock/stock.json.
"""
import csv, subprocess, sys, tempfile, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BOARDS = 5

# MPN -> (how, prototype MPN, LCSC, JLC stock, JLC unit price $, note)
# how: KEEP = same part from JLC stock; SUB = substitute from JLC stock;
#      CONSIGN = buy (DigiKey) and send to JLC, or JLC global sourcing;
#      HAND = we solder it; OPEN = needs a decision.
M = {
 'GCJ188R72A104KA01D':   ('KEEP','GCJ188R72A104KA01D','C161117',56756,0.0601,''),
 'GCM1885C2A103JE02D':   ('CONSIGN','GCM1885C2A103JE02D','',0,0,'10 nF 100 V C0G 0603: no 100 V C0G 10 nF 0603 at JLC; DigiKey 3,493'),
 'CNA6P1X7R2A475K250AE': ('SUB','TCC1210X7R475K101MT','C49451356',34711,0.1487,'same value, 100 V, X7R, 1210; not AEC-Q200'),
 'GYF1H470MCQ1GS':       ('HAND','GYF1H470MCQ1GS','',0,0,'top side; not at JLC (DigiKey 5,782). JLC has plain electrolytics (RVT1H470M0607 C72523) but not a polymer hybrid'),
 'CGA5L2X7R2A105K160AA': ('SUB','CC1206KKX7R0BB105','C70463',131634,0.0809,'1 uF 100 V X7R 1206; not AEC-Q200'),
 'GCM1885C1H103GA16D':   ('KEEP','GCM1885C1H103GA16D','C20042067',2890,0.2516,''),
 'GCM31C5C1H683JA16L':   ('SUB','GRM31C5C1H683JA01L','C77084',7447,0.1701,'same Murata C0G, commercial series'),
 'GCM155R71C104KA55D':   ('KEEP','GCM155R71C104KA55D','C85857',76781,0.0113,''),
 'GCM31C5C2A104JE02L':   ('KEEP','GCM31C5C2A104JE02L','C2891592',2505,0.5107,'C511/C512 are top side'),
 'AC0603KRX7R6BB225':    ('SUB','CC0603KRX7R6BB225','C513691',302966,0.0368,'commercial version of the same Yageo part'),
 'GCM188R71C105KA64D':   ('KEEP','GCM188R71C105KA64D','C161212',10320,0.034,''),
 'GCM32ER71A226KE12L':   ('KEEP','GCM32ER71A226KE12L','C913632',209,0.8717,''),
 'GCM31CR71C106KA64L':   ('KEEP','GCM31CR71C106KA64L','C126600',13535,0.2307,''),
 'GCM1555C1H100JA16D':   ('KEEP','GCM1555C1H100JA16D','C126491',176200,0.0124,''),
 'GCM21BR71C475KA73L':   ('KEEP','GCM21BR71C475KA73L','C90791',570861,0.0349,''),
 'GCM155R71C224KE02D':   ('KEEP','GCM155R71C224KE02D','C126524',66727,0.0194,''),
 'GCM155R71H103KA55D':   ('KEEP','GCM155R71H103KA55D','C91601',312293,0.0064,''),
 'CGA4J2X7R2A104K125AA': ('SUB','CC0805KKX7R0BB104','C106243',1524028,0.0133,'100 nF 100 V X7R 0805; not AEC-Q200'),
 'GCM188R71C474KA55D':   ('KEEP','GCM188R71C474KA55D','C161214',34556,0.0313,''),
 'GCM1885C1H472JA16D':   ('KEEP','GCM1885C1H472JA16D','C343870',12414,0.0262,''),
 'XLD8A24CAHM3_A/I':     ('HAND','XLD8A24CAHM3_A/I','',0,0,'top side, DO-218AC; not at JLC (DigiKey 738). JLC SM8S24CA is DO-218AB: land not checked'),
 'TLMG1100-GS15':        ('KEEP','TLMG1100-GS15','C20433785',1571,0.2685,''),
 'TLMY1100-GS15':        ('KEEP','TLMY1100-GS15','C20433848',2226,0.2573,''),
 'VETH100A1DD1HG3-08':   ('OPEN','VETH100A1DD1HG3-08','C25004999',0,0.1526,'no stock anywhere (12-09). Candidate PESD24VF1BLYL C2443373 (0.3 pF, DFN1006-2) not checked against DEC-012; or leave D501-D504 off the prototypes'),
 'ACT1210E-241-2P-TL00': ('KEEP','ACT1210E-241-2P-TL00','C6114822',166,1.0669,''),
 'FTSH-105-01-L-DV-K':   ('KEEP','FTSH-105-01-L-DV-K','C5155080',4692,1.6377,'top side, bench only'),
 'TSM-106-01-L-DV':      ('KEEP','TSM-106-01-L-DV','C7366102',127,3.0152,'top side, bench only'),
 '74660016R':            ('HAND','74660016R','',0,0,'power terminals; not at JLC (Mouser 665)'),
 'ATM13-2P-BM04':        ('HAND','ATM13-2P-BM04','',0,0,'T1S connectors (JLC 4, DigiKey 2, Mouser 110)'),
 'AT13-2P-BM04':         ('HAND','AT13-2P-BM04','',0,0,'output connectors (JLC 0, DigiKey 169)'),
 'G6KU-2F-Y-T1-TRS DC3': ('SUB','G6KU-2F-Y-TR DC3','C6259328',1824,1.5987,'+85 C part with the standard coil: K501 set-voltage figures (DEC-017 rev. B) differ'),
 '74438356022HT':        ('SUB','74438356022','C5521727',326,2.0248,'same inductor without the HT (150 C) rating'),
 '744383560056HT':       ('CONSIGN','744383560056HT','',0,0,'L302: no Wurth 0.56 uH at JLC (DigiKey 935); other makers are 4.4 x 4.2 mm'),
 'IAUTN08S5N012LATMA1':  ('CONSIGN','IAUTN08S5N012LATMA1','C34722967',17,6.2287,'JLC has 17, 5 boards need 20 (DigiKey 1,051)'),
 'DMC2710UVQ-7':         ('KEEP','DMC2710UVQ-7','C19949265',64,0.257,''),
 'BVR-Z-R0003-1.0':      ('CONSIGN','BVR-Z-R0003-1.0','C6869646',0,1.5353,'shunt R201 (DigiKey 6,336)'),
 'AC0402JR-0710RL':      ('KEEP','AC0402JR-0710RL','C144729',46254,0.0025,''),
 'AC0402JR-0710KL':      ('KEEP','AC0402JR-0710KL','C144731',2452208,0.0018,''),
 'AC0603FR-07107KL':     ('KEEP','AC0603FR-07107KL','C227542',1550,0.0033,''),
 'AC0603FR-072KL':       ('KEEP','AC0603FR-072KL','C125933',248525,0.0034,''),
 'AC0603FR-077K87L':     ('KEEP','AC0603FR-077K87L','C228060',5061,0.0035,''),
 'AC0603FR-072K1L':      ('SUB','RC0603FR-072K1L','C245950',65834,0.0018,'commercial version'),
 'AC0402FR-0726K7L':     ('KEEP','AC0402FR-0726K7L','C226383',11023,0.0027,''),
 'AC0603FR-0749R9L':     ('KEEP','AC0603FR-0749R9L','C144653',32119,0.0036,''),
 'AC0402FR-07383RL':     ('SUB','RC0402FR-07383RL','C276269',9798,0.001,'JLC has 72 of the AC part; the RC part is plentiful'),
 'ERA-3AEB103V':         ('KEEP','ERA-3AEB103V','C190610',85073,0.1152,''),
 'AC0402FR-0749R9L':     ('KEEP','AC0402FR-0749R9L','C144754',212116,0.0017,''),
 'CRCW06030000Z0EAHP':   ('KEEP','CRCW06030000Z0EAHP','C844719',1150450,0.0311,''),
 'AC0402FR-0776K8L':     ('KEEP','AC0402FR-0776K8L','C227225',103,0.0021,''),
 'AC0402FR-0751KL':      ('KEEP','AC0402FR-0751KL','C144749',78886,0.0021,''),
 'AC0402FR-07100KL':     ('KEEP','AC0402FR-07100KL','C144809',976217,0.0027,''),
 'AC0402JR-074K7L':      ('KEEP','AC0402JR-074K7L','C144709',320021,0.0017,''),
 'AC0402JR-070RL':       ('KEEP','AC0402JR-070RL','C138289',2760812,0.0021,''),
 'AC0402JR-072K2L':      ('KEEP','AC0402JR-072K2L','C144718',56646,0.0018,''),
 'AC0402JR-0733RL':      ('KEEP','AC0402JR-0733RL','C144713',379,0.0015,''),
 'RG1005P-1242-B-T5':    ('SUB','ERA-2AEB1242X','C490814',7215,0.0643,'R501: 0.1 %, 25 ppm/K, AEC-Q200; fits R_0402 since library PR 56'),
 'CRCW12061K50FKEA':     ('KEEP','CRCW12061K50FKEA','C844868',5751,0.021,''),
 'CRCW120649R9FKEAHP':   ('KEEP','CRCW120649R9FKEAHP','C4014562',11215,0.0623,''),
 'AC0805FR-07100KL':     ('KEEP','AC0805FR-07100KL','C144587',132903,0.0058,''),
 'ERJ-2RKF1003X':        ('KEEP','ERJ-2RKF1003X','C192169',784420,0.0056,''),
 'ERA-3AEB6980V':        ('SUB','RT0603BRD07698RL','C861525',4751,0.0412,'698 R 0.1 % 25 ppm thin film (Yageo); data sheet not read'),
 'NCU18XH103F6SRB':      ('KEEP','NCU18XH103F6SRB','C162670',59324,0.0638,''),
 'S1751-46R':            ('KEEP','S1751-46R','C3345122',3378,0.54,'ground test loops'),
 'LM74910HQRGERQ1':      ('KEEP','LM74910HQRGERQ1','C50341505',8,7.7965,'8 at JLC for 5 boards: order soon or consign (DigiKey 5,291)'),
 'INA228AQDGSRQ1':       ('OPEN','INA237AIDGSR','C2864837',11554,1.8443,'no INA228 anywhere (12-09). INA237: same pins (Table 5-1 in both), 16-bit, SHUNT_CAL 819.2e6 not 13107.2e6; firmware change. Or leave U202 off'),
 'TMP175AQDGKRQ1':       ('SUB','TMP175AIDGKR','C130043',13,1.5922,'TI, non-automotive'),
 'TPS7B8133QWDRVRQ1':    ('SUB','TPS7B8133QDRVRQ1','C2864449',3197,4.4496,'still AEC-Q100; without wettable flanks'),
 'LMQ66430MC3RXBRQ1':    ('OPEN','LMQ66420MC3RXBRQ1','',3,5.7262,'no LMQ66430MC3 anywhere (12-09). LMQ66420MC3: same family and pins, 2 A not 3 A; JLC 3, DigiKey 17 (12-09): consign'),
 'TPS628502QDRLRQ1':     ('KEEP','TPS628502QDRLRQ1','C3193229',395,1.9402,''),
 'TPS3702AX33QDDCRQ1':   ('CONSIGN','TPS3702AX33QDDCRQ1','C702149',5,3.3014,'JLC has exactly 5; DigiKey 113,113'),
 'S32K344EHT1MMMST':     ('CONSIGN','S32K344EHT1MMMST','C5201248',0,30.566,'BGA: must be machine placed. DigiKey 755. S32K344NHT1MMMST at JLC has no Ethernet MAC (N in NXP ordering code): not a substitute'),
 'IS25LP032D-JNLA3':     ('SUB','IS25LP032D-JNLE','C521283',2205,1.6572,'rated +105 C'),
 'LAN8670D0-E/LMXVAO':   ('CONSIGN','LAN8670D0-E/LMX','',0,0,'user 2026-12-17: D0 consigned, order waits for it (phy.md). Microchip Direct, 465 incoming, about 19 Jan 2027, $2.81. JLC C52047498 has none; its C2 stock is excluded by DEC-030'),
 'TPS2HCS08AQPWPRQ1':    ('SUB','TPS2HCS10AQPWPRQ1','C52150772',25,6.3393,'chosen by the user 2026-12-17 for the prototypes (output-switch.md). No TPS2HCS08 anywhere. TPS2HCS10A: same pins (SLVSGY2A 5.2), 11.3 mOhm, 7 A both channels at 85 C, ILIM 10-25 A (08: to 55 A)'),
 'ABM8AIG-16.000MHZ-8-1Z-T': ('KEEP','ABM8AIG-16.000MHZ-8-1Z-T','C5157931',24,0.9222,''),
 'ECS-3225SMVQ-500-DS-TR': ('SUB','SG-8018CE 50.000000MHz TJHPA','C390511',5155,0.7904,'Epson 50 MHz +-50 ppm 3225, -40..105 C; pin 1 function and edge rate vs RMII timing not checked'),
}

with tempfile.TemporaryDirectory() as d:
    out = os.path.join(d, 'bom.csv')
    subprocess.run(['kicad-cli','sch','export','bom',os.path.join(ROOT,'node60.kicad_sch'),'-o',out,
        '--fields','Reference,Value,Footprint,MPN,Manufacturer,${QUANTITY},${DNP}',
        '--group-by','MPN,${DNP}','--ref-range-delimiter',''], check=True, capture_output=True)
    rows = list(csv.DictReader(open(out)))

w = csv.writer(open(os.path.join(HERE,'jlc_bom_draft.csv'),'w',newline=''))
w.writerow(['How','Designator','Qty/board','Value','Production MPN','Prototype MPN','LCSC Part #','JLC stock','JLC $/pc','Note'])
tot = {}
cost = 0.0
for r in rows:
    if r['DNP'] or r['MPN'].startswith('Busbar'): continue
    how, pm, lc, st, pr, note = M[r['MPN']]
    q = int(r['QUANTITY'])
    tot.setdefault(how, [0,0]); tot[how][0]+=1; tot[how][1]+=q
    if how in ('KEEP','SUB') or (how=='OPEN' and lc): cost += q*BOARDS*pr
    w.writerow([how, r['Reference'], q, r['Value'], r['MPN'], pm, lc, st, pr, note])
print(json.dumps(tot), 'JLC-supplied parts for %d boards: $%.0f' % (BOARDS, cost))
