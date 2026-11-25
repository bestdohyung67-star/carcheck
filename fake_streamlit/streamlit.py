# 테스트용 가짜 streamlit: 실제 화면 없이 app.py를 끝까지 실행하고 화면 출력과 상태값을 기록 (test_week12.py·test_week13.py 전용)
import contextlib, os
PRESS = set(); LOG = []; SEL = {}; NUM = {}
class _State(dict):
    __getattr__ = dict.__getitem__
    def __setattr__(self, k, v): self[k] = v
session_state = _State()
_CACHE = {}
def cache_data(f):
    # 실제 st.cache_data처럼 같은 인자면 저장된 결과를 재사용
    def wrap(*a):
        k = (f.__name__, a)
        if k not in _CACHE: _CACHE[k] = f(*a)
        return _CACHE[k]
    return wrap
@contextlib.contextmanager
def _ctx(*a, **k): yield
container = expander = _ctx
class _Col:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def metric(self, label, value, delta=None): LOG.append(("metric", f"{label}: {value}"))
def tabs(names): return [_ctx() for _ in names]
def columns(spec): return [_Col() for _ in range(spec if isinstance(spec, int) else len(spec))]
def _log(kind):
    def f(*a, **k): LOG.append((kind, str(a[0]) if a else "")); return None
    return f
for _n in ["set_page_config", "caption", "header", "subheader", "success", "warning", "info", "error", "markdown", "table", "write"]:
    globals()[_n] = _log(_n)
def metric(label, value, delta=None): LOG.append(("metric", f"{label}: {value} {delta or ''}"))
def selectbox(label, options, index=0, format_func=str, key=None, help=None):
    if key and key in session_state: return session_state[key]
    choice = SEL.get(label[:2], options[index]); assert choice in options, choice
    format_func(choice)
    if key: session_state[key] = choice
    return choice
def number_input(label, min_value=None, max_value=None, value=None, step=None, key=None, help=None):
    if key:
        if label[:4] in NUM: session_state[key] = NUM[label[:4]]
        session_state.setdefault(key, value if value is not None else min_value)
        return session_state[key]
    return NUM.get(label[:4], value)
def radio(label, options, horizontal=False, key=None):
    choice = SEL.get(label[:2], options[0]); assert choice in options, choice
    if key:
        # 실제 streamlit처럼 key가 있으면 사용자가 고른 값을 session_state에 보관
        if label[:2] in SEL: session_state[key] = choice
        session_state.setdefault(key, choice)
        return session_state[key]
    return choice
# [13주차] 체크박스: 실제 streamlit처럼 key 값을 session_state에 보관하고,
# 한 번 실행(run)에서 그려지지 않은 위젯의 상태는 실행이 끝날 때 지움(_end_run)
_CB_SEEN = set(); _CB_RENDERED = set()
def checkbox(label, value=False, key=None, help=None):
    LOG.append(("checkbox", label))
    if key:
        _CB_SEEN.add(key); _CB_RENDERED.add(key)
        session_state.setdefault(key, value)
        return session_state[key]
    return value
def progress(value, text=None):
    assert 0 <= value <= 1, value   # 실제 streamlit은 범위를 벗어나면 오류
    LOG.append(("progress", f"{value:.3f} {text or ''}"))
def _end_run():
    for k in list(_CB_SEEN - _CB_RENDERED):
        session_state.pop(k, None)
    _CB_SEEN.intersection_update(_CB_RENDERED); _CB_RENDERED.clear()
def select_slider(label, options, value=None): return value
def button(label, type=None, use_container_width=False): return label in PRESS
class StopException(Exception):
    pass
def stop(): raise StopException()
