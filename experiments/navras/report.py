"""Generate the Japanese offline experiment report from the checked CSV files."""
from navras import OUT,ROOT
import csv,json
def data(name):
    with (OUT/(name+'.csv')).open(encoding='utf8') as f: return list(csv.DictReader(f))

def build():
    trajectory = {}
    for row in data('pair'):
        trajectory.setdefault(row['run'],[]).append([row['internal'],int(row['marks']),int(row['pulse'])])
    for row in data('example'):
        if row['branch'] in ('fixed','cut'):
            trajectory.setdefault(row['branch'],[]).append([row['h'],int(row['marks']),int(row['pulse'])])
    counts=lambda n: f"{int(n):,}"
    body=''
    for row in data('summary'):
        body+='<tr>'+''.join('<td>'+counts(row[k])+'</td>' if k!='condition' else '<th scope="row">'+row[k]+'</th>' for k in ['condition','dose','fixed_started','quiet01','delayed','delayed_held'])+'</tr>'
    out=ROOT/'Navras-9.html'
    out.write_text((ROOT/'report-template.txt').read_text(encoding='utf8').replace('@@DATA@@',json.dumps(trajectory,separators=(',',':'))).replace('@@TABLE@@',body),encoding='utf8')
if __name__=='__main__': build()
