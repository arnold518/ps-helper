"""Find a contest or problem in ps-checklist by its link, or import it."""

import re
import time
from datetime import datetime
from urllib.parse import urlsplit

from . import PshError, account

# Judges whose contests ps-checklist can import by itself.
IMPORTED = {'codeforces.com': 'cf', 'atcoder.jp': 'atcoder', 'doj.kr': 'doj'}
PATHS = {
    'problem': {'codeforces.com': r'/(contest|gym)/\d+/problem/\w+', 'atcoder.jp': r'/contests/[\w-]+/tasks/[\w-]+',
                'qoj.ac': r'/problem/\d+', 'oj.uz': r'/problem/view/[\w-]+', 'doj.kr': r'/problems/[\w-]+',
                'acmicpc.net': r'/problem/\d+'},
    'contest': {'codeforces.com': r'/(contest|gym)/\d+', 'atcoder.jp': r'/contests/[\w-]+', 'qoj.ac': r'/contest/\d+',
                'oj.uz': r'/problems/source/[\w-]+', 'doj.kr': r'/(contests/[\w-]+|categories/[\w/-]+)'},
}
WAIT = 90
SAME_PROBLEMS = 0.3


class BadLink(PshError):
    """The link itself is wrong, so trying again later does not help."""


class NotYet(PshError):
    """The link is fine, but ps-checklist does not have its contest or problem yet."""


def is_link(text):
    return '://' in text or bool(re.match(r'[\w-]+(\.[\w-]+)*\.[a-z]{2,}/', text))


def link_key(link, kind):
    """One form for the different links to the same contest or problem."""
    link = link.strip()
    try:
        parts = urlsplit(link if '://' in link else 'https://' + link)
    except ValueError:
        raise BadLink(f'{link} is not a link.') from None
    host = (parts.hostname or '').removeprefix('www.')
    path = parts.path.rstrip('/')
    if host == 'codeforces.com':
        path = re.sub(r'^/problemset/problem/(\d+)/(\w+)$', r'/contest/\1/problem/\2', path)
        path = re.sub(r'^/problemset/gymProblem/(\d+)/(\w+)$', r'/gym/\1/problem/\2', path)
        if kind == 'problem':
            path = re.sub(r'/problem/\w+$', lambda match: '/problem/' + match[0][9:].upper(), path)
    elif host == 'qoj.ac' and kind == 'problem':
        path = re.sub(r'^/contest/\d+/problem/', '/problem/', path)
    elif host == 'doj.kr':
        path = re.sub(r'^/(en|ko|ja|zh-CN)/', '/', path)
    if kind == 'contest' and host in ('codeforces.com', 'qoj.ac', 'atcoder.jp'):
        path = re.sub(r'^(/(?:contest|contests|gym)/[^/]+)/.*$', r'\1', path)
    return host + path


def link_kind(link):
    """'problem', 'contest', or None for a link that is not a known judge's."""
    for kind, paths in PATHS.items():
        host, slash, path = link_key(link, kind).partition('/')
        if re.fullmatch(paths.get(host, '(?!)'), slash + path):
            return kind
    return None


def address(link, kind):
    """The link as ps-checklist writes it."""
    if link_kind(link) is None:
        return link.strip()
    return 'https://' + link_key(link, kind).replace('doj.kr/', 'doj.kr/en/', 1)


def has_link(entry, key, kind):
    return any(value and name != 'standings' and link_key(value, kind) == key for name, value in entry['link'].items())


def matches(entry, link, kind):
    return entry['id'] == link or has_link(entry, link_key(link, kind), kind)


def lookup(entries, link, kind):
    """Return the entry with this link or ps-checklist ID, or None."""
    key = link_key(link, kind)
    found = [entry for entry in entries if entry['id'] == link or has_link(entry, key, kind)]
    if len(found) > 1:
        raise BadLink(f'{link} matches several {kind}s in ps-checklist. Use a judge link.')
    return found[0] if found else None


def find(entries, link, kind):
    entry = lookup(entries, link, kind)
    if entry is None:
        raise PshError(f'{link} is not in your ps-checklist. Add it with psh link.')
    return entry


def link_of(entry, entries, kind):
    """A link that only this entry has. A few contests share theirs, so they need their ID."""
    for name in ('cf', 'atcoder', 'qoj', 'ojuz', 'doj', 'official'):
        if link := entry['link'].get(name):
            key = link_key(link, kind)
            if sum(has_link(other, key, kind) for other in entries) == 1:
                return link
    return entry['id']


def practice_near(state, contest, day):
    """The practice record of this contest nearest to a date, at most a day away."""
    records = [(abs((datetime.strptime(record['date'], '%Y-%m-%d') - day).days), record['id'], record)
               for record in state['practiceRecords'] if record['contestId'] == contest['id']]
    # Judge sync uses UTC dates, which can be a day away.
    return min((record for record in records if record[0] <= 1), default=(None,))[-1]


def search(contests, words):
    words = words.casefold().split()
    found = [contest for contest in contests
             if all(word in f'{contest["title"]} {contest.get("year") or ""}'.casefold() for word in words)]
    return sorted(found, key=lambda contest: str(contest.get('year') or ''), reverse=True)


def fetch_contest(link):
    """Have ps-checklist read a contest from its judge. Nothing is added yet."""
    host, _, path = link_key(link, 'contest').partition('/')
    source = IMPORTED.get(host)
    if source is None or path.startswith('categories/'):
        raise NotYet('ps-checklist cannot import this contest by itself. Add it on the site first.')
    print('Reading the contest from its judge...', flush=True)
    deadline = time.monotonic() + WAIT
    try:
        reply = account.exchange(f'/enqueue/fetch/{source}/contest', {'url': address(link, 'contest')})
        job = reply['job']['jobId']
        while 'data' not in reply:
            # The API sends a message only when the crawler is offline.
            if message := reply['job'].get('message'):
                raise NotYet(message)
            if time.monotonic() > deadline:
                raise NotYet('The crawler has not answered yet.')
            time.sleep(1)
            reply = account.exchange(f'/job/result?id={job}')
    except account.ApiError as error:
        if error.status in (400, 404):
            raise BadLink(f'{link}: {error}') from None
        if error.status == 401:
            raise
        raise NotYet(str(error)) from None
    if not reply['data'].get('problems'):
        raise NotYet('Its problems are not published yet.')
    return source, job, reply['data']


def title_key(title):
    return re.sub(r'[\W_]+', '', (title or '').casefold())


def same_contests(state, source, fetched):
    """Contests that share many problem titles with a fetched one, most first.

    Contest titles do not help: the same contest often has another one on
    another judge. Different contests share about a tenth of their titles.
    """
    titles = {problem['id']: title_key(problem['title']) for problem in state['catalog']['problems']}
    new = {title_key(problem['name']) for problem in fetched['problems']} - {''}
    found = []
    for contest in state['catalog']['contests']:
        known = contest['link'].get(source)
        # Two rounds of one judge can share problems. Only gyms are copies.
        if known and '/gym/' not in known + fetched['url']:
            continue
        old = {titles.get(member['problemId'], '') for member in contest['problems'] or []} - {''}
        shared = len(new & old)
        if shared >= 2 and shared / max(len(new), len(old)) >= SAME_PROBLEMS:
            found.append((shared, contest))
    return sorted(found, key=lambda item: -item[0])


def contest_for(state, link, is_same):
    """Return the contest with this link. Import it if ps-checklist does not have it.

    is_same(contest, shared) asks whether an existing contest is the same one.
    """
    if contest := lookup(state['catalog']['contests'], link, 'contest'):
        return contest
    if link_kind(link) is None:
        raise BadLink(f'{link} is not in ps-checklist, and psh does not know this kind of link.')
    source, job, fetched = fetch_contest(link)
    for shared, contest in same_contests(state, source, fetched)[:3]:
        if is_same(contest, shared):
            return contest
    try:
        saved = account.call('/user/import', {'source': source, 'jobId': job})
    except account.ApiError as error:
        if error.status == 401:
            raise
        raise NotYet(str(error)) from None
    known = {problem['id'] for problem in state['catalog']['problems']}
    state['catalog']['contests'].append(saved['contest'])
    state['catalog']['problems'] += [problem for problem in saved['problems'] if problem['id'] not in known]
    return saved['contest']


def problem_for(state, link, is_same):
    """Return the problem with this link. Import its contest if needed."""
    problems = state['catalog']['problems']
    if problem := lookup(problems, link, 'problem'):
        return problem
    host = link_key(link, 'problem').partition('/')[0]
    if host not in ('codeforces.com', 'atcoder.jp'):
        raise NotYet('ps-checklist does not have this problem. Add it on the site first.')
    contest = contest_for(state, link, is_same)
    if problem := lookup(problems, link, 'problem'):
        return problem
    # The contest is known from another judge, so its problems have other links.
    label = link_key(link, 'problem').rpartition('/')[2]
    for member in contest['problems'] or []:
        if host == 'codeforces.com' and str(member['index']).upper() == label:
            return next(problem for problem in problems if problem['id'] == member['problemId'])
    raise BadLink(f'{contest["title"]} is in ps-checklist, but none of its problems has the link {link}.')
