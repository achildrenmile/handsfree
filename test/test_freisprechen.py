"""python3 -m unittest discover test      needs no microphone, no Whisper and no Hyprland."""
import array, importlib.machinery, importlib.util, math, os, random, subprocess, sys, tempfile, unittest, wave
from pathlib import Path
SCRIPT = Path(__file__).resolve().parent.parent / 'freisprechen'
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader('freisprechen', str(SCRIPT))
f = importlib.util.module_from_spec(importlib.util.spec_from_loader('freisprechen', loader)); loader.exec_module(f)

def sound(path, parts):
    """parts: (seconds, loud). Quiet noise, or a tone in it."""
    r, data = random.Random(1), array.array('h')
    for seconds, loud in parts:
        for i in range(int(seconds * f.RATE)): data.append(int(r.gauss(0, 12) + (4000 * math.sin(i * 0.15) if loud else 0)))
    with wave.open(str(path), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(f.RATE); w.writeframes(data.tobytes())

class Understand(unittest.TestCase):
    def setUp(self): self.h = f.Handsfree(f.arguments(['--dry']))
    def test_wake_word(self):
        self.assertEqual(self.h.understand('Computer, wie ist der Status?'), ('send', 'Wie ist der Status?'))
        self.assertEqual(self.h.understand('Hey Computer. öffne die Liste'), ('send', 'Öffne die Liste'))
    def test_without_wake_word_nothing_is_sent(self):
        for t in ('Wie ist der Status?', 'Mein Computer ist langsam.', 'Computerspiele sind toll.', 'Ja.', '', 'Mikrofon aus.'):
            self.assertEqual(self.h.understand(t)[0], 'drop', t)
    def test_wake_word_alone(self):
        self.assertEqual(self.h.understand('Computer.')[0], 'more')
        self.assertEqual(self.h.understand('funktionierst du?', follow=True), ('send', 'Funktionierst du?'))
        self.assertEqual(self.h.understand('', follow=True)[0], 'drop')
    def test_stop(self):
        self.assertEqual(self.h.understand('Computer, Mikrofon aus.')[0], 'stop')
        self.assertEqual(self.h.understand('Computer, ist das Mikrofon aus?')[0], 'send')
        self.assertEqual(f.Handsfree(f.arguments(['--lang', 'en'])).understand('Computer, microphone off.')[0], 'stop')
    def test_other_wake_word(self):
        h = f.Handsfree(f.arguments(['--wake', 'Alfred']))
        self.assertEqual(h.understand('Alfred, guten Morgen'), ('send', 'Guten Morgen')); self.assertEqual(h.understand('Computer, guten Morgen')[0], 'drop')

class Sound(unittest.TestCase):
    def cut(self, parts):
        with tempfile.TemporaryDirectory() as d:
            sound(Path(d) / 's.wav', parts)
            return [round(n, 1) for _, n in f.Handsfree(f.arguments(['--wav', f'{d}/s.wav'])).sentences()]
    def test_pause_ends_a_sentence(self): self.assertEqual(len(self.cut([(1, 0), (2, 1), (2, 0), (1, 1), (2, 0)])), 2)
    def test_short_pause_does_not(self): self.assertEqual(len(self.cut([(1, 0), (1, 1), (0.8, 0), (1, 1), (2, 0)])), 1)
    def test_silence_and_clicks_are_ignored(self):
        self.assertEqual(self.cut([(4, 0)]), []); self.assertEqual(self.cut([(1, 0), (0.05, 1), (3, 0)]), [])

class Whole(unittest.TestCase):
    def test_nothing_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); run = d / 'run'; run.mkdir(); sound(d / 's.wav', [(1, 0), (1, 1), (2, 0)]); (d / 'model').touch()
            fake = d / 'whisper-cli'; fake.write_text('#!/bin/sh\necho " Computer, wie ist der Status?"\n'); fake.chmod(0o755)
            r = subprocess.run([sys.executable, SCRIPT, '--dry', '--wav', d / 's.wav', '--model', d / 'model', '--whisper', fake],
                               capture_output=True, text=True, env={**os.environ, 'XDG_RUNTIME_DIR': str(run)})
            self.assertEqual(r.returncode, 0, r.stderr); self.assertIn('-> Wie ist der Status?', r.stdout); self.assertEqual(list(run.iterdir()), [])

if __name__ == '__main__': unittest.main()
