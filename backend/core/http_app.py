import base64
import hashlib
import hmac
import json
import logging
import os
import time
import urllib.parse
from .services import ensure_seed_data, get_user_by_id

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger('foodheaven')

_SESSIONS_TTL = 86400 * 7  # 7 days
_REVOKED_TOKENS = set()

_STATUS_TEXT = {
    200: '200 OK',
    201: '201 Created',
    204: '204 No Content',
    400: '400 Bad Request',
    401: '401 Unauthorized',
    403: '403 Forbidden',
    404: '404 Not Found',
    500: '500 Internal Server Error',
}


def _get_signing_secret():
    raw = (
        os.environ.get('FOODHEAVEN_SECRET_KEY')
        or os.environ.get('DATABASE_URL')
        or os.environ.get('FOODHEAVEN_ADMIN_PASSWORD')
        or 'foodheaven-local-dev-secret-key'
    )
    return hashlib.sha256(raw.encode('utf-8')).digest()


def _b64_encode(data_bytes):
    return base64.urlsafe_b64encode(data_bytes).rstrip(b'=').decode('ascii')


def _b64_decode(data_str):
    padding = '=' * (-len(data_str) % 4)
    return base64.urlsafe_b64decode(data_str + padding)


def create_session(user_id):
    payload = {'uid': user_id, 'exp': int(time.time()) + _SESSIONS_TTL}
    payload_b64 = _b64_encode(json.dumps(payload, separators=(',', ':')).encode('utf-8'))
    sig = hmac.new(_get_signing_secret(), payload_b64.encode('ascii'), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64_encode(sig)}"


def get_session_user_id(token):
    if not token or token in _REVOKED_TOKENS or '.' not in token:
        return None
    try:
        payload_b64, sig_b64 = token.split('.', 1)
        expected_sig = hmac.new(_get_signing_secret(), payload_b64.encode('ascii'), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64_encode(expected_sig), sig_b64):
            return None
        payload = json.loads(_b64_decode(payload_b64).decode('utf-8'))
        if time.time() > payload.get('exp', 0):
            return None
        return payload.get('uid')
    except Exception:
        return None


def delete_session(token):
    if token:
        _REVOKED_TOKENS.add(token)


class Router:
    routes = {}

    @classmethod
    def add(cls, method, path, handler):
        clean = '/' + path.strip('/') if path.strip('/') else '/'
        key = (method.upper(), clean)
        cls.routes[key] = handler

    @classmethod
    def match(cls, method, path):
        raw_path = path.split('?')[0]
        clean = '/' + raw_path.strip('/') if raw_path.strip('/') else '/'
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


def _json_response(environ, start_response, status_code, payload):
    headers = [('Content-Type', 'application/json; charset=utf-8')] + _cors_headers(environ) + _security_headers()
    status_line = _STATUS_TEXT.get(status_code, f"{status_code} OK")
    start_response(status_line, headers)
    return [json.dumps(payload, default=str).encode('utf-8')]


def app(environ, start_response):
    method = environ.get('REQUEST_METHOD', 'GET').upper()
    path = environ.get('PATH_INFO', '/') or '/'

    # Handle CORS preflight immediately without requiring DB access
    if method == 'OPTIONS':
        headers = _cors_headers(environ) + _security_headers()
        start_response('204 No Content', headers)
        return [b'']

    try:
        ensure_bootstrapped()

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
            return _json_response(environ, start_response, 404, {'error': f'Route not found: {method} {path}'})

        request = type('Request', (), {
            'method': method,
            'path': path,
            'query': query,
            'json': json_data,
            'user': user,
            'session_id': session_id,
            'environ': environ
        })()

        status_code, resp_data = handler(request, **kwargs)
        return _json_response(environ, start_response, status_code, resp_data)

    except Exception as exc:
        logger.exception("Error handling %s %s: %s", method, path, exc)
        return _json_response(environ, start_response, 500, {
            'error': str(exc) or 'Internal server error',
        })
