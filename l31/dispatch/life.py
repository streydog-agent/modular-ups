"""Cold maintenance record demonstration. Each tuple represents one completed cycle."""
from dataclasses import dataclass
@dataclass
class Face:
    serial:str
    kind:str='dock'
    count:int=0
    history:bool=True
    damaged:bool=False
    inspected_at:int=-1
    lead_limit:int|None=None

    def status(self):
        if (not self.serial or self.history is not True or self.damaged is not False or
                type(self.count) is not int or self.count<0):return 'RETIRE'
        if self.kind=='lead':
            if type(self.lead_limit) is not int or self.lead_limit<1:return 'LIMIT MISSING'
            return 'RETIRE' if self.count>=self.lead_limit else 'BELOW LEAD LIMIT'
        if self.kind not in ('dock','cap','cover'):return 'UNKNOWN PART'
        if self.count>=100:return 'RETIRE'
        if self.count>=80:
            return 'INSPECT' if not 80<=self.inspected_at<=self.count else 'MONITOR'
        return 'BELOW FLAG'

    def inspect(self):
        if self.status()!='INSPECT':raise ValueError('No pending inspection')
        self.inspected_at=self.count

def record(left,right,reason,contacting=None):
    if (left.serial==right.serial or not left.serial or not right.serial
            or reason not in ('factory','deployment','cover','repair','lead')):
        raise ValueError('Untraceable event')
    if reason=='cover':
        if 'cover' not in (left.kind,right.kind):raise ValueError('No cover ID')
        if contacting is False:return
    elif contacting is False:raise ValueError('Only certified noncontact covers are exempt')
    # Count physical history even after a retirement. The status takes precedence.
    for f in (left,right):f.count+=1
