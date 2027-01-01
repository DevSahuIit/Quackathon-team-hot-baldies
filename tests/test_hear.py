"""The ear of our own, without its model: what it takes, what it throws away, and that the page stands without it."""
import pathlib, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from tripbill import hear
bad = 0
def ok(what, good):
    global bad
    if not good: bad += 1; print('WRONG', what)

ok('ready() never fails', hear.ready() in (True, False))
try: import numpy
except ImportError: print('numpy is not here: the rest is skipped'); sys.exit(0)
part = lambda text, **k: types.SimpleNamespace(**{**dict(text=text, no_speech_prob=.1, avg_logprob=-.2, compression_ratio=1.1), **k}); got = []
class Model:
    def transcribe(self, x, **k): got.append(len(x)); return [part(' Plan my days. '), part('noise', no_speech_prob=.9), part('a tree a tree a tree', compression_ratio=3), part('a guess', avg_logprob=-2)], None
hear._model[0] = Model()
ok('only sure words', hear.words(bytes(2 * 16000)) == 'Plan my days.')
ok('too short is nothing', hear.words(bytes(100)) == '' and len(got) == 1)
hear.words(bytes(2 * 16000 * 90 + 1)); ok('never more than 30 seconds', got[-1] == 16000 * 30)
print(bad, 'wrong'); sys.exit(bool(bad))
