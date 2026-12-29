"""Sign in to ps-checklist and call its API."""

import fcntl
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from . import PshError
from .folders import config_dir

SITE = 'https://arnold518.github.io/ps-checklist/'
SIGN_IN = 'Sign in with psh login.'


class ApiError(PshError):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect could carry the password or token to another server."""

    def redirect_request(self, *args):
        return None


def request(url, body=None, headers=None):
    """Return the status and the raw reply. Only a failed connection raises."""
    parts = urlsplit(url)
    if parts.scheme != 'https' and not (parts.scheme == 'http' and parts.hostname in ('localhost', '127.0.0.1')):
        raise PshError(f'{url} is not an https address.')
    data = None if body is None else json.dumps(body).encode()
    call = urllib.request.Request(url, data, {'User-Agent': 'psh', 'Content-Type': 'application/json', **(headers or {})})
    try:
        with urllib.request.build_opener(NoRedirect).open(call, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.read()
    except OSError as error:
        raise PshError(f'{parts.hostname} could not be reached: {getattr(error, "reason", error)}') from None


def decode(data):
    try:
        value = json.loads(data)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def session_path():
    return config_dir() / 'session.json'


def read_session():
    try:
        session = json.loads(session_path().read_text())
        if all(isinstance(session[key], str) for key in ('api', 'auth', 'key', 'email', 'access', 'refresh')):
            return {**session, 'expires': float(session['expires'])}
    except FileNotFoundError:
        raise PshError(f'You are not signed in. {SIGN_IN}') from None
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise PshError(f'{session_path()} cannot be read. {SIGN_IN}')


def write_session(session):
    path = session_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # mkstemp makes the file readable by its owner only.
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix='.session-')
    try:
        with os.fdopen(handle, 'w') as file:
            json.dump(session, file)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def grant(server, kind, body):
    """Ask Supabase for tokens. Return the new session."""
    status, data = request(f'{server["auth"]}/auth/v1/token?grant_type={kind}', body, {'apikey': server['key']})
    reply = decode(data)
    if status != 200 or not all(isinstance(reply.get(key), str) for key in ('access_token', 'refresh_token')):
        raise ApiError(str(reply.get('msg') or f'The sign-in server replied with error {status}.'), status)
    return {**server, 'access': reply['access_token'], 'refresh': reply['refresh_token'],
            'expires': time.time() + float(reply.get('expires_in', 3600))}


def find_server(site):
    """Read the addresses that the site itself uses."""
    address = site.rstrip('/') + '/config.js'
    status, data = request(address)
    match = re.search(r'PS_CHECKLIST_CONFIG\s*=\s*(\{.*\})', data.decode('utf-8', 'replace'), re.S)
    config = decode(match[1]) if status == 200 and match else {}
    server = {'api': config.get('apiBase'), 'auth': config.get('supabaseUrl'), 'key': config.get('supabaseAnonKey')}
    if not all(isinstance(value, str) and value for value in server.values()):
        raise PshError(f'{address} has no sign-in settings.')
    return {name: value.rstrip('/') for name, value in server.items()}


def login(site, email, password):
    server = {**find_server(site), 'email': email}
    write_session(grant(server, 'password', {'email': email, 'password': password}))


def renew(used):
    """Replace an expired session, unless another psh already did."""
    with open(config_dir() / 'session.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        session = read_session()
        if session['access'] == used:
            server = {key: session[key] for key in ('api', 'auth', 'key', 'email')}
            try:
                session = grant(server, 'refresh_token', {'refresh_token': session['refresh']})
            except ApiError as error:
                if error.status in (400, 401, 403):
                    raise PshError(f'Your session has ended. {SIGN_IN}') from None
                raise
            write_session(session)
        return session


def call(path, body=None):
    """Call the ps-checklist API as the signed-in user."""
    return exchange(path, body)['data']


def exchange(path, body=None):
    """The same, with the whole reply: a running job has no data yet."""
    session = read_session()
    if session['expires'] < time.time() + 60:
        session = renew(session['access'])
    for attempt in range(2):
        status, data = request(session['api'] + path, body, {'Authorization': 'Bearer ' + session['access']})
        if status != 401 or attempt:
            break
        session = renew(session['access'])
    reply = decode(data)
    if status in (200, 202) and reply.get('ok') is True:
        return reply
    error = reply.get('error')
    message = error.get('message') if isinstance(error, dict) else None
    raise ApiError(message or f'ps-checklist replied with error {status}.', status)
