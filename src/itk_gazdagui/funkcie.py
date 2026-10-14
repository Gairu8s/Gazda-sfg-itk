#!/usr/bin/python
import json
import os #noreorder
from datetime import datetime
import itkdb
import sys
import os

# Zistenie adresára aplikácie aj pre funkcie.py
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Definovanie priečinka pre dáta
DATA_MODULE_JSINS = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_MODULE_JSINS, exist_ok=True)



def get_cdata( line, fields ):
    """
Spracuje riadok textu oddelený čiarkami a vráti slovník priradzujúci hodnoty k daným poliam.

Čo vložiť do funkcie (vstupné parametre):
    - line (str): Jeden riadok textu obsahujúci dáta oddelené čiarkami (napr. "hodnota1,hodnota2,hodnota3").
    - fields (list): Zoznam reťazcov predstavujúcich názvy kľúčov/polí (napr. ["id", "name", "status"]).
"""
    values = line.strip().split(',')
    cdata = {}
    for f in range(len(fields)):
        cdata[fields[f]] = values[f]
    return cdata

def get_testdata(c,testID):
    """
Komunikuje s ITk serverom, sťahuje detailné dáta o konkrétnom teste a ošetruje chyby prístupu.

Čo vložiť do funkcie (vstupné parametre):
    - c (itkdb.Client): Aktívna a overená inštancia klienta ITk databázy.
    - testID (str): Unikátny reťazec alebo ID konkrétneho testovacieho behu (testRun ID).
"""
    global bad_connection
    try:
        resp = c.get('getTestRun',json ={'testRun':testID})
    except Exception as e:
        resp = None
        if e.__class__.__name__ == 'Forbidden' :
            bad_connection = True

    return resp


def get_components(c, verbose):
    """
Prechádza komponenty v definovanej dávke, vyhľadáva ich testovacie behy a ukladá ich výsledky do lokálnych JSON súborov.

Čo vložiť do funkcie (vstupné parametre):
    - c (itkdb.Client): Aktívna a overená inštancia klienta ITk databázy.
    - verbose (bool): Logická hodnota (True/False) určujúca, či sa má vypisovať podrobný log.
"""
    global bad_connection, w_data
    #iPRODUCTION_CUNI
    batch_check = c.get('getBatch', json={ "id": "69d65f28b3d4daa62c2efdca" })
    for item in batch_check["components"]:
        SN = item['serialNumber']
        module_type = item['type']
        print(SN)
        #print(module_type)
        #if module_type['code'] != "R4":
        #    continue

        any_testruns_found = True
        try:
            testruns_resp = c.get('listTestRunsByComponent', json ={"filterMap":{'serialNumber': SN}})
        except Exception as e:
            any_testruns_found = False
            if e.__class__.__name__ == 'Forbidden' :
                bad_connection = True
            if verbose : print(e)
            print(" Skipping: did not find the test runs ")
            continue

        if any_testruns_found:
            for testrun in testruns_resp:
                testrun_code = testrun['testType']['code']
                testID = testrun['id']
                
                if testrun_code == 'ATLAS18_RECOVERY':
                    testData = get_testdata(c, testID)
                    if testData is not None:
                        out_json = os.path.join(DATA_MODULE_JSINS, f"{SN}_{testrun_code}_{testID}.json")
                        with open(out_json, 'w') as f2:
                            json.dump(testData, f2, indent=2)
                            
                elif testrun_code == 'MODULE_IV_PS_V1':
                    testData = get_testdata(c, testID)
                    if testData is not None and testData.get('results') is not None:
                        out_json = os.path.join(DATA_MODULE_JSINS, f"{SN}_{testrun_code}_{testID}.json")
                        with open(out_json, 'w') as f2:
                            json.dump(testData, f2, indent=2)
                            
                elif testrun_code == 'MODULE_IV_PS_BONDED':
                    testData = get_testdata(c, testID)
                    if testData is not None and testData.get('results') is not None:
                        if 'w_data' in globals():
                            w_data.append(testData)
                        out_json = os.path.join(DATA_MODULE_JSINS, f"{SN}_{testrun_code}_{testID}.json")
                        with open(out_json, 'w') as f2:
                            json.dump(testData, f2, indent=2)
                            
                elif testrun_code == 'MODULE_IV_AMAC':
                    testData = get_testdata(c, testID)
                    if testData is not None and testData.get('results') is not None:
                        out_json = os.path.join(DATA_MODULE_JSINS, f"{SN}_{testrun_code}_{testID}.json")
                        with open(out_json, 'w') as f2:
                            json.dump(testData, f2, indent=2)
        else:
            print(f"NO TESTRUNS FOUND, SN {SN}")

    print("Done")

def main(args):
    """
Hlavná aplikačná logika, ktorá spracováva argumenty z príkazového riadku a spúšťa proces sťahovania komponentov.

Čo vložiť do funkcie (vstupné parametre):
    - args (argparse.Namespace): Objekt obsahujúci spracované argumenty z terminálu (napr. výsledok z `parser.parse_args()`).
"""
    verbose = args.verbose
    #client = itkdb.Client() #expires_after=dict(days=1) )
    #query all sensors listed in inputfilepath -> create local database in components_DB
    if verbose : print(" calling the <get_components> now ")
    get_components(client, verbose)

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description = 'Create local database of modules')
    parser.add_argument('-v', '--verbose', dest = 'verbose',action="store_true", help = 'To write more processing details')
    args = parser.parse_args()

    client = itkdb.Client() # expires_after=dict(days=1) )
    client.user._access_code1 = "0"
    client.user._access_code2 = "0"
    client.user.authenticate()

    main(args)
    