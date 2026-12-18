#!/usr/bin/env python3
"""Check citations between the drafts in this repository.

The drafts cite each other as "Section N of {{ALIAS}}" (or "Appendix N
of {{ALIAS}}"), where ALIAS is TRUST-FRAMEWORK, DAI or FEDERATION.
tools/family-refs.json records, for every cited number, the title of
the section it is meant to cite. This script compares that record with
the section titles in the rendered drafts (versioned/*.txt, built by
`make next`), so a renumbering in one draft cannot silently redirect a
citation in another.

usage: tools/check-family-refs.py [--renumber | --record]
  (no option)  report citations whose number is unrecorded or now
               holds a different title; exit 1 if any
  --renumber   rewrite each citation whose recorded title moved to a
               new number, and update the record
  --record     record the titles now at every cited number; use only
               after checking that each citation points where intended
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, 'tools', 'family-refs.json')
ALIAS = {
    'TRUST-FRAMEWORK': 'draft-mcguinness-oauth-id-assertion-framework',
    'DAI': 'draft-mcguinness-oauth-domain-authorized-issuer',
    'FEDERATION': 'draft-mcguinness-oauth-id-assertion-federation',
}
CITE = re.compile(r'(Section|Appendix)(\s+)((?:[0-9]+|[A-Z])(?:\.[0-9]+)*)(\s+of\s+)'
                  r'\{\{(' + '|'.join(ALIAS) + r')\}\}')


def headings(alias):
    files = sorted(glob.glob(os.path.join(ROOT, 'versioned', ALIAS[alias] + '-*.txt')))
    if not files:
        sys.exit('no rendered text for %s; run make next' % alias)
    lines = open(files[-1], encoding='utf-8').read().replace('\f', '\n').split('\n')
    out = {}
    for i, line in enumerate(lines):
        m = re.match(r'^(?:Appendix ([A-Z])|([0-9]+(?:\.[0-9]+)*|[A-Z](?:\.[0-9]+)+))\.\s+(\S.*)$', line)
        if not m:
            continue
        title, j = m.group(3).strip(), i + 1
        while j < len(lines) and re.match(r'^ {4,}\S', lines[j]) and len(lines[j].split()) < 12:
            title += ' ' + lines[j].strip()
            j += 1
        out[m.group(1) or m.group(2)] = title
    return out


def sources():
    return sorted(glob.glob(os.path.join(ROOT, 'draft-*.md')))


def citations():
    for path in sources():
        text = open(path).read()
        for m in CITE.finditer(text):
            yield path, text[:m.start()].count('\n') + 1, m.group(5), m.group(3)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    record = json.load(open(MAP)) if os.path.exists(MAP) else {}
    heads = {a: headings(a) for a in ALIAS}
    if mode == '--record':
        new = {}
        for _, _, alias, num in citations():
            new.setdefault(alias, {})[num] = heads[alias].get(num, '?')
        json.dump(new, open(MAP, 'w'), indent=2, sort_keys=True)
        print('recorded', sum(len(v) for v in new.values()), 'cited sections')
        return 0
    if mode == '--renumber':
        moves = {}
        for alias, nums in record.items():
            for num, title in nums.items():
                if heads[alias].get(num) != title:
                    found = [n for n, t in heads[alias].items() if t == title]
                    if len(found) == 1:
                        moves[(alias, num)] = found[0]
        for path in sources():
            text = open(path).read()
            def sub(m):
                new = moves.get((m.group(5), m.group(3)))
                if not new:
                    return m.group(0)
                word = 'Appendix' if new[0].isalpha() else 'Section'
                return word + m.group(2) + new + m.group(4) + '{{' + m.group(5) + '}}'
            open(path, 'w').write(CITE.sub(sub, text))
        for (alias, num), new in moves.items():
            record[alias][new] = record[alias].pop(num)
        json.dump(record, open(MAP, 'w'), indent=2, sort_keys=True)
        print('renumbered', len(moves), 'cited sections; run make next and check again')
        return 0
    bad = 0
    for path, line, alias, num in citations():
        want = record.get(alias, {}).get(num)
        have = heads[alias].get(num)
        if want is None or want != have:
            bad += 1
            print('%s:%d: Section %s of %s is "%s", recorded "%s"' % (
                os.path.basename(path), line, num, alias, have, want))
    total = sum(1 for _ in citations())
    print('%d citations between the drafts, %d to check' % (total, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
