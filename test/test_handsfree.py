"""python3 -m unittest discover test      needs no microphone, no Whisper and no Hyprland."""
import array, importlib.machinery, importlib.util, math, os, random, signal, subprocess, sys, tempfile, time, unittest, wave
from pathlib import Path
SCRIPT = Path(__file__).resolve().parent.parent / 'handsfree'
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader('handsfree', str(SCRIPT))
f = importlib.util.module_from_spec(importlib.util.spec_from_loader('handsfree', loader)); loader.exec_module(f)

def sound(path, parts, noise=12):
    """parts: (seconds, loud). Quiet noise, or a tone in it; loud None: true silence, as from a microphone that just starts."""
    r, data = random.Random(1), array.array('h')
    for seconds, loud in parts:
        for i in range(int(seconds * f.RATE)): data.append(0 if loud is None else int(r.gauss(0, noise) + (4000 * math.sin(i * 0.15) if loud else 0)))
    with wave.open(str(path), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(f.RATE); w.writeframes(data.tobytes())

class Understand(unittest.TestCase):
    def setUp(self): self.h = f.Handsfree(f.arguments(['--dry']))
    def test_wake_word(self):
        self.assertEqual(self.h.understand('Computer, wie ist der Status?'), ('send', 'Wie ist der Status?'))
        self.assertEqual(self.h.understand('Hey Computer. öffne die Liste'), ('send', 'Öffne die Liste'))
    def test_wake_word_after_other_sentences(self):
        self.assertEqual(self.h.understand('Das passt so. Computer, wie ist der Status?'), ('send', 'Wie ist der Status?'))
    def test_without_wake_word_nothing_is_sent(self):
        for t in ('Wie ist der Status?', 'Mein Computer ist langsam.', 'Computerspiele sind toll.', 'Ja.', '', 'Mikrofon aus.'):
            self.assertEqual(self.h.understand(t)[0], 'drop', t)
    def test_wake_word_alone(self):
        self.assertEqual(self.h.understand('Computer.')[0], 'more')
        self.assertEqual(self.h.understand('funktionierst du?', follow=True), ('send', 'Funktionierst du?'))
        self.assertEqual(self.h.understand('', follow=True)[0], 'drop')
    def test_stop_in_every_language(self):
        for x in ('Mikrofon aus.', 'microphone off', 'spegni il microfono', 'coupe le micro !', 'apaga el micrófono'):
            self.assertEqual(self.h.understand('Computer, ' + x)[0], 'stop', x)
        self.assertEqual(self.h.understand('Computer, ist das Mikrofon aus?')[0], 'send')
        self.assertEqual(f.Handsfree(f.arguments(['--stop', 'ugasni mikrofon'])).understand('Computer, ugasni mikrofon.')[0], 'stop')
    def test_mute(self):
        for x in ('stumm.', 'Mute', 'schalt dich stumm', 'pause', 'silencio'): self.assertEqual(self.h.understand('Computer, ' + x)[0], 'mute', x)
        self.assertEqual(self.h.understand('Stumm.')[0], 'drop'); self.assertEqual(self.h.understand('Computer, mach eine Pause beim Bauen')[0], 'send')
    def test_other_wake_words(self):
        h = f.Handsfree(f.arguments(['--wake', 'Alfred, Ordinateur']))
        self.assertEqual(h.understand('Alfred, guten Morgen'), ('send', 'Guten Morgen')); self.assertEqual(h.understand('Ordinateur, ouvre la liste'), ('send', 'Ouvre la liste'))
        self.assertEqual(h.understand('Computer, guten Morgen')[0], 'drop')
    def test_messages(self):
        for lang, t in f.TEXT.items(): self.assertEqual(set(t), set(f.TEXT['en']), lang); self.assertIn('{w}', t['how'])
        self.assertEqual(f.Handsfree(f.arguments(['--ui', 'fr'])).t['sent'], 'Envoyé'); self.assertEqual(f.Handsfree(f.arguments(['--ui', 'xx'])).t['sent'], 'Sent')

class Display(unittest.TestCase):
    def test_what_it_is_told(self):
        with tempfile.TemporaryDirectory() as d:
            sound(Path(d) / 's.wav', [(1, 0), (1.5, 1), (2, 0), (1.5, 1), (2, 0), (0.15, 1), (2, 0)]); told = []
            h = f.Handsfree(f.arguments(['--dry', '--wav', f'{d}/s.wav'])); h.wave.tell = lambda **k: told.append(k); h.wave.link = True
            heard = iter(['Nur ein Gespräch.', 'Computer, los']); h.text_of = lambda pcm: next(heard); h.run()
            self.assertEqual([k['state'] for k in told if 'state' in k], ['note', 'listen', 'think', 'hide', 'listen', 'think', 'sent', 'hide'])
            self.assertTrue(all(0 <= k['level'] for k in told if 'level' in k)); self.assertGreater(max(k.get('level', 0) for k in told), 0.5)

class Mute(unittest.TestCase):
    def test_microphone_is_closed_and_opened_again(self):
        with tempfile.TemporaryDirectory() as d:                    # a pw-record that counts its starts and gives quiet noise
            Path(d, 'pw-record').write_text(f'#!/bin/sh\necho $$ >> {d}/pids\nexec cat /dev/zero\n'); Path(d, 'pw-record').chmod(0o755); Path(d, 'm').touch()
            env = {**os.environ, 'PATH': f'{d}:' + os.environ['PATH']}
            p = subprocess.Popen([sys.executable, SCRIPT, '--dry', '--no-wave', '--ui', 'en', '--model', f'{d}/m', '--whisper', 'true'], env=env, stdout=subprocess.PIPE, text=True)
            pids = lambda: [int(x) for x in Path(d, 'pids').read_text().split()]
            try:
                self.assertIn('Listening', p.stdout.readline()); time.sleep(0.4); self.assertEqual(len(pids()), 1)
                os.kill(p.pid, signal.SIGUSR1); self.assertIn('Muted', p.stdout.readline()); time.sleep(0.4)
                self.assertFalse(Path(f'/proc/{pids()[0]}').exists()); self.assertEqual(len(pids()), 1)
                os.kill(p.pid, signal.SIGUSR1); self.assertIn('Listening', p.stdout.readline()); time.sleep(0.4); self.assertEqual(len(pids()), 2)
            finally: p.terminate(); p.wait(5); p.stdout.close()
            self.assertFalse(Path(f'/proc/{pids()[1]}').exists())

class Languages(unittest.TestCase):
    def ask(self, lang, heard, times=1):
        h = f.Handsfree(f.arguments(['--lang', lang])); asked = []
        def whisper(path, l): asked.append(l); return ('Computer, x', heard if l == 'auto' else l)
        h.whisper = whisper
        for _ in range(times): h.text_of(b'\0\0' * 100)
        return asked, h
    def test_one(self): self.assertEqual(self.ask('de', 'pt')[0], ['de'])
    def test_any(self): self.assertEqual(self.ask('auto', 'pt')[0], ['auto'])
    def test_list(self): self.assertEqual(self.ask('de,en', 'en')[0], ['auto'])
    def test_not_in_the_list_is_heard_again_in_the_last_language(self):
        asked, h = self.ask('de,en', 'pt'); self.assertEqual(asked, ['auto', 'de'])
        h.last = 'en'; h.text_of(b'\0\0' * 100); self.assertEqual(asked[-1], 'en')

class Sound(unittest.TestCase):
    def cut(self, parts, noise=12):
        with tempfile.TemporaryDirectory() as d:
            sound(Path(d) / 's.wav', parts, noise)
            return [round(n, 1) for _, n in f.Handsfree(f.arguments(['--wav', f'{d}/s.wav'])).sentences()]
    def test_pause_ends_a_sentence(self): self.assertEqual(len(self.cut([(1, 0), (2, 1), (2, 0), (1, 1), (2, 0)])), 2)
    def test_short_pause_does_not(self): self.assertEqual(len(self.cut([(1, 0), (1, 1), (0.8, 0), (1, 1), (2, 0)])), 1)
    def test_noisy_room_after_true_silence(self):
        self.assertEqual(self.cut([(1, None), (12, 0)], 45), []); self.assertEqual(len(self.cut([(1, None), (5, 0), (2, 1), (2, 0), (2, 1), (3, 0)], 45)), 2)
    def test_silence_and_clicks_are_ignored(self):
        self.assertEqual(self.cut([(4, 0)]), []); self.assertEqual(self.cut([(1, 0), (0.05, 1), (3, 0)]), [])

FAKE = '''#!/bin/sh
while [ $# -gt 0 ]; do [ "$1" = -of ] && out=$2; shift; done
echo '{"result":{"language":"de"},"transcription":[{"text":" Computer, wie ist der Status?"}]}' > "$out.json"
'''

class Whole(unittest.TestCase):
    def test_nothing_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); run = d / 'run'; run.mkdir(); sound(d / 's.wav', [(1, 0), (1, 1), (2, 0)]); (d / 'model').touch()
            fake = d / 'whisper-cli'; fake.write_text(FAKE); fake.chmod(0o755)
            r = subprocess.run([sys.executable, SCRIPT, '--dry', '--no-wave', '--wav', d / 's.wav', '--model', d / 'model', '--whisper', fake],
                               capture_output=True, text=True, env={**os.environ, 'XDG_RUNTIME_DIR': str(run)})
            self.assertEqual(r.returncode, 0, r.stderr); self.assertIn('-> Wie ist der Status?', r.stdout); self.assertEqual(list(run.iterdir()), [])

if __name__ == '__main__': unittest.main()
