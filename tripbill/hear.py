"""Speech to text on this computer, so a voice goes to nobody. An extra: pip install faster-whisper. Without it the page uses the speech service of the browser."""
import importlib.util, threading

MODEL = 'base.en'  # 140 MB, loaded once. About 2 seconds for a sentence on a small laptop
RATE, LONGEST = 16000, 30  # samples a second, seconds
NAMES = 'Planning a trip in India: Goa, Delhi, Mumbai, Bengaluru, Jaipur, Udaipur, Srinagar, Kochi, Mathura, Pune. The budget is 30,000 rupees.'
_model, _one = [None], threading.Lock()


def ready(): return bool(importlib.util.find_spec('faster_whisper'))


def load():
    with _one:
        if not _model[0]:
            from faster_whisper import WhisperModel
            _model[0] = WhisperModel(MODEL, device='cpu', compute_type='int8', cpu_threads=3)
        return _model[0]


def words(sound):
    """sound: 16,000 samples a second, 16 bits, one channel. The sentence, or '' when nobody spoke or the words are only a guess."""
    import numpy as np
    x = np.frombuffer(sound[:len(sound) // 2 * 2][:2 * RATE * LONGEST], dtype='<i2').astype('float32') / 32768
    if len(x) < RATE // 4: return ''
    model = load()
    with _one:
        parts, _ = model.transcribe(x, language='en', beam_size=1, initial_prompt=NAMES, condition_on_previous_text=False, vad_filter=True)
        return ' '.join(p.text.strip() for p in parts if p.no_speech_prob < .6 and p.avg_logprob > -1 and p.compression_ratio < 2.2).strip()
