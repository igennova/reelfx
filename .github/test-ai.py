"""What reelfx says when Google Gemini refuses. Its error pages are made up here: nothing goes online. Usage: test-ai.py"""
import io, json, os, sys, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from reelfx import ai_editor as a

page = lambda code, status, msg, **kw: (code, json.dumps(dict(error=dict(code=code, message=msg, status=status, **kw))))
QUOTA = 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://ai.google.dev/gemini-api/docs/rate-limits. '
FREE = '* Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: {}, model: gemini-3.1-pro\nPlease retry in 34.2s.'
ID = lambda i: [dict(violations=[dict(quotaId=i)])]
PRO = 'gemini-3.1-pro-preview'
LIST = [dict(id=i, name=i.title()) for i in ('gemini-flash-latest', 'gemini-3.5-flash-lite', 'gemini-3.6-flash', 'gemini-3.8-flash', PRO)]


def says(answer, model=PRO, listed=True):
    a.provider = lambda: 'gemini'; a.chosen = lambda p: model; a.load_key = lambda p='': 'not-a-key'
    a._MODELS.clear(); a._MODELS.update({'gemini': (0, LIST)} if listed else {})
    def urlopen(req, timeout=0):
        if isinstance(answer, dict):
            return io.BytesIO(json.dumps(answer).encode())
        raise urllib.error.HTTPError(req.full_url, answer[0], 'x', {}, io.BytesIO(answer[1].encode()))
    a.urllib.request.urlopen = urlopen
    try:
        return a.ask('rules', 'hi')
    except a.Problem as e:
        assert 'not-a-key' not in json.dumps(e.problem) and '{' not in e.problem['detail'], e.problem
        return e.problem
    except RuntimeError as e:
        return str(e)


for answer, title, more in [
        (page(400, 'INVALID_ARGUMENT', 'API key not valid. Please pass a valid API key.'), 'Your Gemini key does not work', dict(connect=True)),
        (page(400, 'INVALID_ARGUMENT', 'API key expired. Please renew the API key.'), 'Your Gemini key does not work', dict(connect=True)),
        (page(429, 'RESOURCE_EXHAUSTED', QUOTA + FREE.format(0), details=ID('GenerateRequestsPerDayPerProjectPerModel-FreeTier')), 'Gemini-3.1-Pro-Preview is not in your free Gemini plan', dict(use='gemini-flash-latest')),
        (page(429, 'RESOURCE_EXHAUSTED', QUOTA + FREE.format(20), details=ID('GenerateRequestsPerDayPerProjectPerModel-FreeTier')), 'You have used up your Gemini key for today', dict(use='gemini-flash-latest')),
        (page(429, 'RESOURCE_EXHAUSTED', QUOTA + FREE.format(5), details=ID('GenerateRequestsPerMinutePerProjectPerModel-FreeTier')), 'Too many questions for your Gemini key right now', dict(text='35 seconds')),
        (page(404, 'NOT_FOUND', 'This model models/x is no longer available to new users.'), 'Google does not offer Gemini-3.1-Pro-Preview any more', dict(use='gemini-flash-latest')),
        (page(400, 'FAILED_PRECONDITION', 'User location is not supported for the API use.'), 'Google does not offer the Gemini key in your country', dict(connect=True)),
        (page(403, 'PERMISSION_DENIED', 'Your project has been denied access.'), 'Google does not let this key use Gemini', dict(connect=True)),
        (page(503, 'UNAVAILABLE', 'This model is currently experiencing high demand.'), 'Google Gemini is busy right now', dict(retry=True)),
        ((502, '<html>Bad gateway</html>'), 'Google Gemini is busy right now', dict(retry=True)),
        (page(400, 'INVALID_ARGUMENT', 'Request contains an invalid argument.'), 'Google Gemini could not do this', dict(retry=True))]:
    got = says(answer)
    assert got['title'] == title, (title, got)
    for k, v in more.items():
        assert (got['use']['id'] if k == 'use' else v in got['text'] and v if k == 'text' else got.get(k)) == v, (k, got)
gone = page(404, 'NOT_FOUND', 'models/x is not found for API version v1beta')
assert says(gone, 'gemini-flash-latest')['use']['id'] == 'gemini-3.8-flash', 'the newest Flash itself fails: offer the next one'
assert says(gone, 'gemini-2.5-flash', listed=False)['use'] == dict(id='gemini-flash-latest', name='Gemini Flash')
assert 'use' not in says(gone, 'gemini-flash-latest', listed=False), 'never offer the model that just failed'
ok = lambda **kw: dict(candidates=[kw])
assert says(ok(content=dict(parts=[dict(text='hm', thought=True), dict(text='{"a":'), dict(text='1}')]))) == (dict(a=1), 0)
assert 'ran out of room' in says(ok(finishReason='MAX_TOKENS', content={})) and 'declined' in says(ok(finishReason='SAFETY')) and 'declined' in says(dict(promptFeedback=dict(blockReason='OTHER_POLICY')))
assert 'empty answer' in says({})
assert a.explain('429 insufficient_quota You exceeded your current quota', 'openai', 'gpt-5')['kind'] == 'money' and a.explain('401 bad', 'openai', 'gpt-5')['kind'] == 'login'
print('ok: what Gemini refuses, in plain words')
