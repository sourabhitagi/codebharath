"""Data integrity tests; no backend is needed. Python standard library only."""
import csv,json
from datetime import datetime,date
from pathlib import Path
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parent
def read(p):
    with (ROOT/p).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def js(p): return json.loads((ROOT/p).read_text(encoding='utf-8'))
def unique(rows,key,count):
    assert len(rows)==count and len({r[key] for r in rows})==count,(key,count)
    return {r[key]:r for r in rows}
def main():
    users=unique(read('org/employees.csv'),'id',18); deps=unique(read('org/departments.csv'),'id',7); vendors=unique(read('org/vendors.csv'),'id',10)
    budgets=unique(read('org/budgets.csv'),'department_id',7); assert set(budgets)==set(deps)
    for u in users.values():
        assert u['department_id'] in deps
        for field in ('manager_id','delegate_id'):
            assert not u[field] or u[field] in users and u[field]!=u['id']
        seen={u['id']}; manager=u['manager_id']
        while manager:
            assert manager not in seen;seen.add(manager);manager=users[manager]['manager_id']
        if u['leave_from']: assert date.fromisoformat(u['leave_from'])<=date.fromisoformat(u['leave_to'])
    for d in deps.values(): assert users[d['head_id']]['department_id']==d['id']
    for b in budgets.values(): assert int(b['budget_total'])-int(b['budget_spent'])==int(b['budget_remaining'])>=0
    for x in read('org/delegations.csv'):
        assert x['approver_id'] in users and x['delegate_id'] in users and x['approver_id']!=x['delegate_id']
        assert users[x['approver_id']]['delegate_id']==x['delegate_id']
        assert date.fromisoformat(x['valid_from'])<=date.fromisoformat(x['valid_to'])
    assert {v['status'] for v in vendors.values()}=={'approved','blacklisted','pending'}
    policies=js('policies/rules.json')['rules']; assert set(policies)=={f'P-{i:02}' for i in range(1,11)}
    for p in policies: assert (ROOT/'policies'/f'{p}.md').exists()
    inbox=unique(js('requests/inbox.json'),'id',31); expected=unique(js('requests/expected_outputs.json'),'source_id',31); assert set(inbox)==set(expected)
    for rid,r in inbox.items():
        assert r['requester_id'] in users and r['department_id']==users[r['requester_id']]['department_id']
        datetime.fromisoformat(r['created_at'])
        e=expected[rid]
        if e['vendor_id']: assert e['vendor_id'] in vendors and vendors[e['vendor_id']]['name']==e['vendor']
        assert all(p in policies for p in e['policy_codes'])
        assert all(x in inbox for x in e.get('related_request_ids',[]))
        if e.get('expected_owner_id'): assert e['expected_owner_id'] in users
        if e['decision']=='workflow_created':
            assert e['estimated_cost']>0 and e['quantity']>0 and vendors[e['vendor_id']]['status']=='approved'
            a=e['approval_basis']; rules=policies['P-01']['parameters']['approval_bands'];qr=policies['P-02']['parameters']['bands']
            assert e['approvers']==next(b['roles'] for b in rules if b['max_inclusive'] is None or a<=b['max_inclusive'])
            assert e['quotes_required']==next(b['required'] for b in qr if b['max_inclusive'] is None or a<=b['max_inclusive'])
            assert e['budget_status']==('exception_required' if e['estimated_cost']>int(budgets[r['department_id']]['budget_remaining']) else 'within_budget')
    assert expected['R001']['estimated_cost']==70000 and expected['R001']['quotes_required']==2 and expected['R001']['expected_owner_id']=='E02'
    assert inbox['R009']['department_id']==inbox['R010']['department_id'] and expected['R009']['vendor_id']==expected['R010']['vendor_id']
    assert expected['R009']['estimated_cost']+expected['R010']['estimated_cost']==expected['R010']['approval_basis']==44000
    assert expected['R005']['decision']=='blocked' and expected['R014']['intent']=='question' and expected['R015']['missing_fields']==['estimated_cost'] and expected['R031']['related_request_ids']==['R001']
    cases=unique(read('history/cases.csv'),'case_id',300); steps=read('history/past_cases.csv');assert len(steps)==2475
    grouped=defaultdict(list)
    for c in cases.values(): assert c['requester_id'] in users and c['department_id'] in deps and c['vendor_id'] in vendors
    for s in steps:
        assert s['case_id'] in cases and (s['owner_id']=='SYSTEM' or s['owner_id'] in users)
        ready,start,end=[datetime.fromisoformat(s[k]) for k in ('ready_at','started_at','completed_at')]
        assert ready<=start<=end
        assert abs((start-ready).total_seconds()/3600-float(s['wait_hours']))<1e-6
        assert abs((end-start).total_seconds()/3600-float(s['work_hours']))<1e-6
        grouped[s['case_id']].append(s)
    assert set(grouped)==set(cases)
    for cid,ss in grouped.items():
        assert [int(s['sequence']) for s in ss]==list(range(1,len(ss)+1))
        assert ss[0]['ready_at']==cases[cid]['created_at'] and ss[-1]['completed_at']==cases[cid]['completed_at']
        assert all(a['completed_at']==b['ready_at'] for a,b in zip(ss,ss[1:]))
    assert Counter(map(len,grouped.values()))=={7:75,8:150,10:75}
    print('PASS: 18 employees, 7 departments/budgets, 10 vendors, 10 policies, 31 source and expected cases, 300 historical cases, 2475 sequential steps. All checked references, thresholds, amounts and timestamps valid.')
if __name__=='__main__':main()
