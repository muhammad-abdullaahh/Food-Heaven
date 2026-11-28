import json
import logging
import os
import secrets
import time
import urllib.parse
from .services import ensure_seed_data, get_user_by_id

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger('foodheaven')

# In-memory session store (mapping session_token -> user_id)
_SESSIONS = {}
_SESSIONS_TTL = 86400 * 7  # 7 days


def create_session(user_id):
    token = secrets.token_urlsafe(32)
    _SESSIONS[token] = {'user_id': user_id, 'expires': time.time() + _SESSIONS_TTL}
    return token


def get_session_user_id(token):
    if not token or token not in _SESSIONS:
        return None
    data = _SESSIONS[token]
    if time.time() > data['expires']:
        del _SESSIONS[token]
        return None
    return data['user_id']


def delete_session(token):
    if token in _SESSIONS:
        del _SESSIONS[token]


class Router:
    routes = {}

    @classmethod
    def add(cls, method, path, handler):
        key = (method.upper(), path.rstrip('/'))
        cls.routes[key] = handler

    @classmethod
    def match(cls, method, path):
        clean = path.split('?')[0].rstrip('/')
        key = (method.upper(), clean)
        if key in cls.routes:
            return cls.routes[key], {}
        
        # Check dynamic integer parameter: e.g. /api/menu/<int:id>
        for (m, p), handler in cls.routes.items():
            if m != method.upper():
                continue
            if '<int:' in p:
                parts_p = p.split('/')
                parts_c = clean.split('/')
                if len(parts_p) == len(parts_c):
                    kwargs = {}
                    matched = True
                    for pp, pc in zip(parts_p, parts_c):
                        if pp.startswith('<int:') and pp.endswith('>'):
                            var_name = pp[5:-1]
                            try:
                                kwargs[var_name] = int(pc)
                            except ValueError:
                                matched = False
                                break
                        elif pp != pc:
                            matched = False
                            break
                    if matched:
                        return handler, kwargs
        return None, {}


def _cors_headers(environ):
    req_origin = environ.get('HTTP_ORIGIN', '').strip()
    allowed_raw = os.environ.get('FRONTEND_URL', '*').strip() or '*'
    if allowed_raw == '*':
        allow_origin = '*'
    else:
        allowed = [o.strip().rstrip('/') for o in allowed_raw.split(',') if o.strip()]
        allow_origin = req_origin if req_origin.rstrip('/') in allowed else (allowed[0] if allowed else '*')

    return [
        ('Access-Control-Allow-Origin', allow_origin),
        ('Access-Control-Allow-Methods', 'GET, POST, PUT, PATCH, DELETE, OPTIONS'),
        ('Access-Control-Allow-Headers', 'Content-Type, Authorization'),
        ('Vary', 'Origin'),
    ]


def _security_headers():
    return [
        ('X-Content-Type-Options', 'nosniff'),
        ('X-Frame-Options', 'DENY'),
        ('Referrer-Policy', 'strict-origin-when-cross-origin'),
    ]


_BOOTSTRAPPED = False


def ensure_bootstrapped():
    global _BOOTSTRAPPED
    if not _BOOTSTRAPPED:
        ensure_seed_data()
        _BOOTSTRAPPED = True


def app(environ, start_response):
    ensure_bootstrapped()

    method = environ.get('REQUEST_METHOD', 'GET').upper()
    path = environ.get('PATH_INFO', '/') or '/'

    # Handle CORS preflight
    if method == 'OPTIONS':
        headers = _cors_headers(environ) + _security_headers()
        start_response('204 No Content', headers)
        return [b'']

    # Extract user from Bearer header or cookie
    user = None
    auth_header = environ.get('HTTP_AUTHORIZATION', '').strip()
    session_id = None
    if auth_header.lower().startswith('bearer '):
        session_id = auth_header[7:].strip()
    else:
        cookie_str = environ.get('HTTP_COOKIE', '')
        for part in cookie_str.split(';'):
            if '=' in part:
                k, v = part.strip().split('=', 1)
                if k == 'foodheaven_session':
                    session_id = v.strip()

    if session_id:
        uid = get_session_user_id(session_id)
        if uid:
            user = get_user_by_id(uid)

    # Read body
    json_data = {}
    if method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        try:
            content_length = int(environ.get('CONTENT_LENGTH', 0) or 0)
        except ValueError:
            content_length = 0
        if content_length > 0:
            raw_body = environ['wsgi.input'].read(content_length)
            try:
                json_data = json.loads(raw_body.decode('utf-8'))
            except Exception:
                json_data = {}

    # Query string parsing
    qs = environ.get('QUERY_STRING', '')
    query = {k: v[0] if len(v) == 1 else v for k, v in urllib.parse.parse_qs(qs).items()}

    handler, kwargs = Router.match(method, path)
    if not handler:
        headers = [('Content-Type', 'application/json; charset=utf-8')] + _cors_headers(environ) + _security_headers()
        start_response('404 Not Found', headers)
        return [json.dumps({'error': f'Route not found: {method} {path}'}).encode('utf-8')]

    request = type('Request', (), {
        'method': method,
        'path': path,
        'query': query,
        'json': json_data,
        'user': user,
        'session_id': session_id,
        'environ': environ
    })()

    try:
        status_code, resp_data = handler(request, **kwargs)
    except Exception as exc:
        logger.exception("Error handling %s %s: %s", method, path, exc)
        status_code = 500
        resp_data = {'error': str(exc) or 'Internal server error'}

    headers = [('Content-Type', 'application/json; charset=utf-8')] + _cors_headers(environ) + _security_headers()
    start_response(f"{status_code} OK", headers)
    return [json.dumps(resp_data).encode('utf-8')]
