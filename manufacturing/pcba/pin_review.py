"""Read a second pin table from Debian KiCad 9 symbols. No manufacturer qualification."""
from pathlib import Path
import re
from functools import lru_cache

from boards import BOARDS, HERE, OUT, digest, table, write

mappings = {
    'SN74LVC1G123':('74xGxx','74LVC1G123'),
    'SN74LVC1G97':('74xGxx','74LVC1G97'),
    'SN74LVC2G74':('74xGxx','74LVC2G74'),
    'MCP3204':('Analog_ADC','MCP3204'),
    'STM32G474RE':('MCU_ST_STM32G4','STM32G474R_B-C-E_Tx'),
    'INA241A2':('Amplifier_Current','INA241A2xDDF'),
    'INA241A4':('Amplifier_Current','INA241A4xDDF'),
    'INA241A3I':('Amplifier_Current','INA241A3xDDF'),
    'INA241A3D':('Amplifier_Current','INA241A3xDGK'),
    'TPS3808':('Power_Supervisor','TPS3808DBV'),
    'ISO7720F':('Isolator','ISO7720DWV'),
    'UCC27511A':('Driver_FET','UCC27511ADBV'),
    'AP63200':('Regulator_Switching','AP63200WU'),
    'LM2733':('Regulator_Switching','LM2733XMF'),
    'SQJQ112E':('Transistor_FET','SQJQ112E')
}


@lru_cache(None)
def symbols(lib):
    path = Path('/usr/share/kicad/symbols')/(lib+'.kicad_sym')
    return digest(path),{s.split('"')[0]:s for s in path.read_text().split('\n\t(symbol "')[1:]}


def examine():
    rows = []
    for n in BOARDS:
        data = table(OUT/n/'Pads.csv')
        for item in table(OUT/n/'Assembly.csv'):
            ref,code = item['reference'],item['candidate']
            match = next((v for k,v in mappings.items() if code.startswith(k)),None)
            if match is None:
                continue
            lib,family = match
            filehash,stock = symbols(lib)
            base = family
            while True:
                body=stock[base]
                parent=re.search(r'\(extends "([^"]+)"',body)
                if not parent:
                    break
                base=parent[1]
            pins = {num:name for name,num in re.findall(r'\(name "([^"]+)"[^"]*?\(number "(\d+)"',body)}
            actual = {r['pin']:r for r in data if r['ref']==ref and r['pin']}
            assert set(pins)==set(actual),(ref,code,pins,actual)
            for num in sorted(pins,key=int):
                name = pins[num]
                pin = actual[num]
                verdict = 'name match' if pin['function'].upper()==name.upper() else 'review name or alias'
                if code.startswith('INA241') and num=='4':
                    assert pin['net'].lstrip('/') in ('PGND','BUS_RET')
                    verdict='grounded - confirm reserved pin requirement'
                rows.append([n,ref,code,num,pin['function'],pin['net'],lib,family,base,name,verdict,filehash,'HOLD'])
    return rows


if __name__=='__main__':
    write(HERE/'Stock.csv','board ref candidate pin design_name net library family pin_source stock_name check library_sha256 release',examine())
