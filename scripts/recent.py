"""Refresh the five newest public activities inside one marked README block."""
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import quote
from zoneinfo import ZoneInfo

USER = 'ihshamim'
LIMIT = 5
START = '<!-- latest-activity:start -->'
END = '<!-- latest-activity:end -->'
README = Path(__file__).resolve().parents[1] / 'README.md'
DHAKA = ZoneInfo('Asia/Dhaka')
REPO = re.compile(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+')
SHA = re.compile(r'[a-f0-9]{40}')
BOT_SUBJECTS = {'Refresh public GitHub activity'}


def api(path):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': USER + '-profile'}
    if os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    url = 'https://api.github.com/' + path
    try:
        response = urlopen(Request(url, headers=headers), timeout=15)
    except HTTPError as err:
        if err.code not in (401, 403) or 'Authorization' not in headers:
            raise
        # Both endpoints are public. Some installation tokens restrict user events.
        del headers['Authorization']
        response = urlopen(Request(url, headers=headers), timeout=15)
    with response:
        return json.load(response)


def item(when, repo, kind, title, path):
    if not REPO.fullmatch(repo) or not when or not title:
        return None
    title = ' '.join(title.splitlines()[0].split())
    if not title or title in BOT_SUBJECTS:
        return None
    instant = dt.datetime.fromisoformat(when.replace('Z', '+00:00'))
    if instant.tzinfo is None or instant > dt.datetime.now(dt.timezone.utc):
        return None
    return (instant, repo, kind, title, 'https://github.com/' + repo + '/' + path)


def commit_entry(commit):
    repo = commit.get('repository') or {}
    author = commit.get('author') or {}
    if repo.get('private') is not False or author.get('login', '').lower() != USER:
        return None
    sha = commit.get('sha', '')
    if not SHA.fullmatch(sha):
        return None
    data = commit['commit']
    return item(data['committer']['date'], repo['full_name'], 'Commit',
                data['message'], 'commit/' + sha)


def event_entry(event, known):
    if event.get('public') is not True or event.get('actor', {}).get('login', '').lower() != USER:
        return None
    repo = event['repo']['name']
    if not REPO.fullmatch(repo):
        return None
    when = event['created_at']
    kind = event['type']
    payload = event.get('payload') or {}
    action = payload.get('action', '')
    if kind == 'PushEvent':
        sha = payload.get('head') or ''
        if not SHA.fullmatch(sha):
            return None
        path = 'commit/' + sha
        url = 'https://github.com/' + repo + '/' + path
        if url in known:
            return None
        # Push events may only include a SHA, especially for non-default branches.
        data = api('repos/' + repo + '/commits/' + sha)
        author = data.get('author') or {}
        if author.get('type') == 'Bot' or (author.get('login') or '').endswith('[bot]'):
            return None
        return item(when, repo, 'Push', data['commit']['message'], path)
    if kind in ('PullRequestEvent', 'IssuesEvent', 'IssueCommentEvent',
                'PullRequestReviewEvent', 'PullRequestReviewCommentEvent'):
        record = payload.get('pull_request') or payload.get('issue') or {}
        number = record.get('number') or payload.get('number')
        if not isinstance(number, int) or number < 1:
            return None
        pr = kind.startswith('PullRequest') or 'pull_request' in record
        label = 'Pull request' if pr else 'Issue'
        if 'Comment' in kind:
            if action != 'created':
                return None
            label = 'Comment'
        elif kind == 'PullRequestReviewEvent':
            label = 'Review'
        elif action not in ('opened', 'closed', 'reopened', 'merged'):
            return None
        elif record.get('merged') and action == 'closed':
            label = 'Merged PR'
        else:
            label = action.capitalize() + (' PR' if pr else ' issue')
        url = ('pull/' if pr else 'issues/') + str(number)
        if label == 'Comment' and isinstance((payload.get('comment') or {}).get('id'), int):
            fragment = 'discussion_r' if kind == 'PullRequestReviewCommentEvent' else 'issuecomment-'
            url += '#' + fragment + str(payload['comment']['id'])
        if label == 'Review' and isinstance((payload.get('review') or {}).get('id'), int):
            url += '#pullrequestreview-' + str(payload['review']['id'])
        title = record.get('title') or f'#{number}'
        return item(when, repo, label, title, url)
    if kind == 'ReleaseEvent' and action == 'published':
        release = payload.get('release') or {}
        tag = release.get('tag_name')
        if tag:
            return item(when, repo, 'Release', release.get('name') or tag,
                        'releases/tag/' + quote(tag, safe=''))
    if kind in ('CreateEvent', 'ForkEvent', 'PublicEvent'):
        if kind == 'CreateEvent' and payload.get('ref_type') != 'repository':
            return None
        if kind == 'ForkEvent':
            repo = (payload.get('forkee') or {}).get('full_name', '')
        verb = {'CreateEvent': 'Created', 'ForkEvent': 'Forked', 'PublicEvent': 'Published'}[kind]
        return item(when, repo, 'Repository', verb + ' ' + repo, '')
    return None


def include_new_commits(entries):
    """Check active public default branches before the search index catches up."""
    repos = api(f'users/{USER}/repos?type=owner&sort=pushed&direction=desc&per_page=100')
    for repo in repos[:10]:
        name = repo.get('full_name', '')
        if repo.get('private') is not False or not REPO.fullmatch(name):
            continue
        if len(entries) >= LIMIT and name != f'{USER}/{USER}' and repo.get('pushed_at'):
            cutoff = sorted((e[0] for e in entries.values()), reverse=True)[LIMIT - 1]
            if dt.datetime.fromisoformat(repo['pushed_at'].replace('Z', '+00:00')) < cutoff:
                continue
        try:
            commits = api(f'repos/{name}/commits?author={USER}&per_page=8')
            for commit in commits:
                entry = commit_entry(dict(commit, repository=repo))
                if entry:
                    entries[entry[-1]] = entry
        except (OSError, ValueError, KeyError, TypeError):
            continue


def latest():
    # Search also covers commits made before GitHub's recent event window.
    entries = {}
    try:
        result = api('search/commits?q=author:' + USER + '&sort=committer-date&order=desc&per_page=30')
        for commit in result['items']:
            entry = commit_entry(commit)
            if entry:
                entries[entry[-1]] = entry
    except (OSError, ValueError, KeyError, TypeError):
        print('::warning::Commit search unavailable. Checking public events.')
    try:
        include_new_commits(entries)
    except (OSError, ValueError, KeyError, TypeError):
        print('::warning::Direct repository check unavailable. Using the activity feeds.')
    try:
        events = api('users/' + USER + '/events/public?per_page=100')
        for event in events:
            if len(entries) >= LIMIT:
                cutoff = sorted((entry[0] for entry in entries.values()), reverse=True)[LIMIT - 1]
                if dt.datetime.fromisoformat(event['created_at'].replace('Z', '+00:00')) < cutoff:
                    break
            try:
                entry = event_entry(event, entries)
            except (OSError, ValueError, KeyError, TypeError):
                continue
            if entry:
                key = (event.get('id') or entry[-1]) if event['type'] in ('PullRequestEvent', 'IssuesEvent') else entry[-1]
                entries.setdefault(key, entry)
    except (OSError, ValueError, KeyError, TypeError):
        print('::warning::Public events unavailable. Using public commits.')
    return sorted(entries.values(), key=lambda row: row[0], reverse=True)[:LIMIT]


def render(entries):
    rows = []
    for instant, repo, kind, title, url in entries:
        date = instant.astimezone(DHAKA).strftime('%d %b %Y · %I:%M %p')
        if len(title) > 84:
            title = title[:81].rsplit(' ', 1)[0] + '…'
        # Keep untrusted titles as HTML text, never Markdown or workflow commands.
        rows.append(f'  <li><a href="{html.escape(url)}">{html.escape(title)}</a><br>'
                    f'<sub>{html.escape(kind)} · {html.escape(repo)} · {date} (UTC+6)</sub></li>')
    return '<ul>\n' + '\n'.join(rows) + '\n</ul>'


def refresh(path=README):
    original = path.read_text(encoding='utf-8')
    if original.count(START) != 1 or original.count(END) != 1 or original.index(START) > original.index(END):
        print('::warning::Activity markers missing or ambiguous. README unchanged.')
        return
    before, tail = original.split(START)
    old, after = tail.split(END)
    entries = latest()
    if len(entries) < min(old.count('<li>'), LIMIT) or not entries:
        print('::warning::Incomplete activity data. Keeping the previous list.')
        return
    updated = before + START + '\n' + render(entries) + '\n' + END + after
    if updated != original:
        temp = path.with_suffix('.md.tmp')
        temp.write_text(updated, encoding='utf-8')
        temp.replace(path)
    print(f'Checked {len(entries)} public activities. README changed: {updated != original}')


if __name__ == '__main__':
    refresh()
