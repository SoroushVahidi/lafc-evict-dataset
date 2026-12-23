import argparse,csv
from mini import groups,pairs
p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--out',required=True);p.add_argument('--strict',action='store_true');a=p.parse_args()
with open(a.out,'w',newline='') as f:
 w=csv.writer(f);w.writerow(['family','capacity','decision_id','horizon','a','b','loss_a','loss_b'])
 for key,rows in groups(a.input):
  for i,j in pairs(rows,a.strict):w.writerow(list(key)+[rows[i]['candidate_page_id'],rows[j]['candidate_page_id'],rows[i]['y_loss'],rows[j]['y_loss']])
