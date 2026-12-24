"""Verify the actual EasyEDA ENET export; no schematic-source assumptions."""
from pathlib import Path
import argparse,json

def verify(path):
    data=json.loads(path.read_text(encoding='utf-8'))
    components={c['props']['Designator']:c for c in data['components'].values()}
    checks=[]
    def check(name,condition):
        checks.append({'check':name,'passed':bool(condition)})
    check('36 distinct component references',len(components)==36)
    def pin(ref,number):
        return next((p['net'] for p in components[ref]['pinInfoMap'].values()
                     if p['number']==str(number)),None)
    core={1:'GND',2:'DWL_REQ',3:'GND',4:'GND',5:'SDA',6:'+3V3_IO',7:'SCL',
          8:'IRQ',9:'GND',10:'VEN',12:'+5V_READER',13:'+5V_READER',
          14:'TXLDO_OUT',15:'RXN',16:'RXP',17:'VMID',18:'TXLDO_OUT',19:'TX2',
          20:'GND',21:'TX1',22:'TXLDO_OUT',26:'CORE_1V8',27:'CORE_1V8',
          28:'+5V_READER',29:'XTAL2',30:'XTAL1',31:'CORE_1V8',39:'WKUP_REQ',41:'GND'}
    for n,net in core.items():check(f'U1 pin {n} = {net}',pin('U1',n)==net)
    for n in [11,32,33,34,35,36,38]:check(f'U1 mandatory open pin {n}',pin('U1',n)=='')
    check('U1 37 DCDC_EN library name correct',next(p['name'] for p in components['U1']['pinInfoMap'].values() if p['number']=='37')=='DCDC_EN')
    rails=['+5V_READER','+5V_READER','+5V_READER','+3V3_IO','CORE_1V8','CORE_1V8','TXLDO_OUT','TXLDO_OUT','VMID']
    for i,net in enumerate(rails,1):
        check(f'C{i} rail and ground',pin('C'+str(i),1)==net and pin('C'+str(i),2)=='GND')
    for n,net in enumerate(['+5V_READER','+3V3_IO','GND','SDA','SCL','IRQ','VEN','DWL_REQ'],1):
        check(f'J1 pin {n} = {net}',pin('J1',n)==net)
    pairs={'R1':['+3V3_IO','SDA'],'R2':['+3V3_IO','SCL'],'R3':['VEN','GND'],
           'R4':['DWL_REQ','GND'],'R5':['WKUP_REQ','GND'],'L1':['TX1','EMC_P'],
           'L2':['TX2','EMC_N'],'C12':['EMC_P','GND'],'C13':['EMC_N','GND'],
           'C14':['EMC_P','MATCH_P'],'C15':['EMC_N','MATCH_N'],
           'C16':['MATCH_P','GND'],'C17':['MATCH_N','GND'],
           'R6':['MATCH_P','ANT_P'],'R7':['MATCH_N','ANT_N'],
           'C18':['RXP','RX_P_TAP'],'C19':['RXN','RX_N_TAP'],
           'R8':['RX_P_TAP','EMC_P'],'R9':['RX_N_TAP','EMC_N'],
           'R10':['RX_P_TAP','ANT_P'],'R11':['RX_N_TAP','ANT_N'],
           'J2':['ANT_P','ANT_N'],'C10':['XTAL1','GND'],'C11':['XTAL2','GND']}
    for ref,nets in pairs.items():check(ref+' two-pin topology',[pin(ref,n) for n in [1,2]]==nets)
    for n,net in enumerate(['XTAL1','GND','XTAL2','GND'],1):check(f'Y1 pin {n}',pin('Y1',n)==net)
    check('CORE domain distinct from external IO',pin('U1',31)!=pin('U1',6))
    check('TX domain distinct from external 5V',pin('U1',14)!=pin('U1',13))
    return {'source_file':path.name,'pass_count':sum(c['passed'] for c in checks),
            'fail_count':sum(not c['passed'] for c in checks),'checks':checks,
            'limits':['Connectivity only; no electrical/ERC clearance assertion',
                      '23/24/25 reader-only treatment still pending',
                      'RX branch mutual exclusion is an assembly rule, not proven by netlist',
                      'No evidence of RF matching or actual board function']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('netlist',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    report=verify(a.netlist);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f"{report['pass_count']} PASS / {report['fail_count']} FAIL; exported connectivity only")
    raise SystemExit(bool(report['fail_count']))
