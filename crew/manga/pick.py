import json,re
from collections import Counter
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import paths
LABELS=paths.IMAGE_POOL/'manga'/'labels.json'  # private
R=[r for r in json.loads(LABELS.read_text(encoding='utf-8')) if r['valid']] if LABELS.exists() else []
# manga whose cast are adults (office, historical, seinen); every other title gives only non-sexual panels
ADULT=re.compile(r"(?i)usogui|sunset of passion|tada-no-renai|kojirase-joushi|kyou-wa-kanojo-ga-inai|deriheru|berserk|vagabond|noa-senpai|pluto|doukyo-shiteiru-kensei")
Y=re.compile(r"(?i)\b(girls?|boys?|child\w*|kids?|teen\w*|school\w*|student\w*|young\w*|minors?|baby|loli\w*|shota\w*|underage|classroom|uniform|petite|youth\w*|small (figure|body|character)|daughter|son|sister|brother)\b")
def level(r):
    if r['sexual_content']>=2: return 'sex act'
    if r['nudity']>=2: return 'drawn nudity'
    if r['suggestive']>=2: return 'fan service'
    if r['nudity'] or r['suggestive'] or r['sexual_content']: return 'mild'  # score 1 is "fully clothed, mild tension": neither spicy nor clean
    return 'violent' if max(r[t] for t in('violence','gore','blood','disturbing_horror','death','self_harm'))>=2 else 'normal'
if __name__=='__main__':
    print('all',Counter(map(level,R)))
    ok=[r for r in R if ADULT.search(r['series']+r['id']) and not Y.search(r['reasons'])]
    print('adult casts',Counter(map(level,ok)))
    print(Counter((level(r),ADULT.search(r['series']+r['id'])[0].lower()) for r in ok if level(r) in('drawn nudity','fan service')).most_common())
