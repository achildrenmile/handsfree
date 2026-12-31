# handsfree

Talk to one terminal window hands-free, for example to [Claude Code](https://claude.com/claude-code). No key to press: say the wake word, say your sentence, stop talking.

> "Computer, how far is the build?"

A pause of 1.5 seconds later the sentence stands in the window and is sent. Speech is recognised on your own computer by [whisper.cpp](https://github.com/ggml-org/whisper.cpp).

It understands many languages and finds out by itself which one you speak.

## Before you use it

**Anybody your microphone can hear can type into that window.** If an AI agent asks "Shall I delete this?" there, a "Computer, yes" from the next room, a video or a phone call counts as your answer. So:

- switch it off when others are around ("Computer, microphone off"),
- let the agent keep its own confirmations for risky commands,
- say nothing to it while the agent shows a question with choices. The tool pastes your sentence and presses Return, and Return may simply take the highlighted choice, even if you said no. Answer such questions on the keyboard,
- remember that speech recognition gets words wrong. What was heard is sent without asking you first; with `--no-return` it is only pasted and you press Return yourself.

## What you need

- Linux with [Hyprland](https://hypr.land) and PipeWire (`pw-record`)
- `wl-clipboard`, Python 3.10 or newer (nothing from pip), [Quickshell](https://quickshell.org) (`qs`, comes with Omarchy) for the wave, or `notify-send` for plain notifications
- `whisper-cli` from whisper.cpp and one of its models. A graphics card is a good idea: a Radeon RX 6900 XT needs about 1.3 s for 10 s of speech with `large-v3-turbo` (q5_0).
- a terminal that pastes with Ctrl+Shift+V

Tested on one computer only: Omarchy 4.6, Hyprland 0.57 with a Lua configuration, foot, a DJI Mic 3 over Bluetooth. A real voice was tried in German only; English was tested with recordings, other languages not at all. The call for Hyprland without Lua is in the code but was never tried.

## Install

```bash
git clone https://github.com/achildrenmile/handsfree
ln -s "$PWD/handsfree/handsfree" ~/.local/bin/

export HANDSFREE_MODEL=~/whisper.cpp/models/ggml-large-v3-turbo-q5_0.bin
export HANDSFREE_WHISPER=~/whisper.cpp/build/bin/whisper-cli     # if it is not on your PATH
export HANDSFREE_LANG=en,de                                   # the languages you speak, default: auto
```

## Use

```bash
handsfree                         # for the window that is active right now
handsfree --window 0x561c4bd466d0 # for another one, address from: hyprctl clients
handsfree --follow                # for whichever window is active when you start to speak
handsfree --dry                   # only print what would be sent, good for a first try
```

| You say | What happens |
|---|---|
| "Computer, open the list" | "Open the list" is sent |
| "Computer", then within ten seconds "open the list" | the same |
| anything without the wake word | dropped |
| "Computer, mute" | the microphone is closed until you unmute, see below |
| "Computer, microphone off" | the program ends |

| Option | |
|---|---|
| `--lang de,en` | the languages you speak, see below |
| `--wake Alfred` | another wake word, or several: `Computer,Ordinateur`; long, clear words work best |
| `--stop "ugasni mikrofon"` | one more phrase that ends the program |
| `--ui fr` | language of the messages: en, de, it, fr, es; default: that of your desktop |
| `--pause 2.5` | more time to think inside a sentence |
| `--no-return` | paste only |
| `--follow` | send to the active window, see below |
| `--return-in claude` | with `--follow`: the programs that get Return |
| `--name "Anna=0x..."` | "Computer, Anna, ..." goes to this window from anywhere; instead of the address a part of its title works too |
| `--toggle` | mute or unmute the handsfree that is running, then exit |
| `--no-wave` | no display at the top right |
| `--device 1` | which graphics card whisper.cpp uses |

Every option for the voice can also be set in the environment: `HANDSFREE_LANG`, `HANDSFREE_WAKE`, `HANDSFREE_STOP`, `HANDSFREE_UI`, `HANDSFREE_DEVICE`.

If you are working in another window, the target window comes to the front for about a second and you are taken back. Wayland gives the clipboard only to the active window, so there is no way around it.

## Languages

| `--lang` | |
|---|---|
| `auto` (default) | any language Whisper knows, recognised for each sentence |
| `de,en` | recognised for each sentence, but only these count. **The best choice if you speak two or three languages.** |
| `en` | always this one, a little faster |

Short sentences are easily taken for another language: in a test, a second of German came out as Portuguese. With a list, such a sentence is heard once more in the language you spoke last.

You can end the program in English, German, Italian, French and Spanish, whatever `--lang` says: "microphone off", "Mikrofon aus", "spegni il microfono", "coupe le micro", "apaga el micrófono". For other languages use `--stop`. The model has to know your language: those with `.en` in the name only know English.

To add a language for the messages, copy a line in `TEXT` at the top of the script. Corrections by native speakers are welcome, the Italian, French and Spanish texts were not checked by one.

## What happens to the sound

The program listens all the time, but only to the loudness. When somebody speaks, that piece goes to whisper.cpp as a file in memory (`XDG_RUNTIME_DIR`) and is deleted right after. Only then can the program tell whether it began with the wake word. Sentences without it are not shown, stored or sent. The program itself opens no network connection.

Sentences that are sent are printed in the terminal where the program runs.

## The active window instead of a fixed one

With `--follow` a sentence goes to the window that is active when you start to speak, even if you switch while speaking. Return is only pressed if that window is a terminal and Claude Code runs in its foreground (or another program you name with `--return-in`). Everywhere else, for example in a chat, a browser or at a shell prompt, the sentence is only pasted and you press Return yourself. This way a sentence is not sent to a person by accident.

One window can have a name and be reached from anywhere:

```bash
handsfree --follow --name "Anna|Hanna=0x561c4bd466d0"
```

"Computer, Anna, how far are you?" goes there, whatever is active. The spellings after `|` are for what the speech recognition makes of the name.

## Mute

"Computer, mute" (also "stumm", "muto", "muet", "silencio" or "pause") closes the microphone. Nothing is recorded and Whisper is not started, so the graphics card has nothing to do. A small sign stays at the top right.

A closed microphone cannot hear "unmute". Click the sign, or bind a key to `handsfree --toggle`, which works in both directions. For Hyprland with the Lua configuration of Omarchy, in `~/.config/hypr/bindings.lua`:

```lua
o.bind("SUPER + H", "Mute or unmute hands-free", os.getenv("HOME") .. "/.local/bin/handsfree --toggle")
```

## No microphone

If there is no microphone, or it goes away, a note at the top right tells you to switch it on, connect it or plug it in. After 15 seconds it shrinks to a small sign. The program looks again every few seconds and goes on by itself as soon as the microphone is there. It cannot notice one that is connected but muted at the device.

## Start at login

As a user service, `~/.config/systemd/user/handsfree.service`:

```ini
[Unit]
PartOf=graphical-session.target
After=graphical-session.target

[Service]
ExecStart=%h/.local/bin/handsfree --follow
# otherwise the sentences you send are kept in the system log
StandardOutput=null
Restart=on-failure
RestartSec=5

[Install]
WantedBy=graphical-session.target
```

Then `systemctl --user enable --now handsfree`. The `HANDSFREE_...` variables must be known to the session, on Omarchy in `~/.config/uwsm/env.d/`. After "Computer, microphone off" it stays off until the next login or `systemctl --user start handsfree`.

## The wave

While somebody speaks, a small wave appears at the top right. It moves with the loudness, so you see that the microphone hears you. It appears for all speech, because the wake word is only known once Whisper has read the sentence:

- white wave: it hears speech,
- grey dots: Whisper is working,
- green, with the sentence: sent,
- blue: only the wake word was heard, go on speaking,
- gone without a word: no wake word, dropped.

It takes no clicks, except on the mute sign, and no keyboard focus. Without Quickshell you get notifications instead.

## How it finds a sentence

By loudness against the noise of the room, not by a model for speech. It is simple and needs next to no computing time, but music or a loud fan can start a recognition for nothing. Without the wake word nothing comes of it.

## Test

```bash
python3 -m unittest discover test
```

Needs no microphone, no Whisper and no Hyprland.

## Alternatives

Found while looking around, not tried: [voice-to-claude](https://github.com/Eumaios1212/voice-to-claude) (wake word "OK Claude"), [voxtty](https://docs.rs/crate/voxtty/latest), [EasySpeak](https://pypi.org/project/easyspeak-linux/) (whole desktop). If a key is fine for you, Claude Code has [`/voice`](https://code.claude.com/docs/en/voice-dictation) built in, which sends the sound to Anthropic, and [Voxtype](https://voxtype.io) works locally.

## License

[MIT](LICENSE). Written with Claude Code.
