# Before class

> *Ten minutes this week, so that nobody is stuck at the gate at 09:05.*

| | |
|---|---|
| **Time** | 10 min |
| **You need** | The laptop or VM you will use in class |
| **You'll leave with** | The word **Ready** on your screen |

You need Python 3.9 or newer, a browser and any code editor. There is nothing else to install: no packages, no cloud account, no model key. After the download, the labs work without internet.

## Four steps

### 1 · Check Python {2 min}

Open a terminal. On Windows that's **PowerShell**. On a Mac it's **Terminal**.

```
python --version
```

**You should see:** `Python 3.9` or a higher number.

If the command isn't found, or the number starts with 2, try `python3 --version`. If that one works, type `python3` wherever a lab says `python`. If neither works, install Python from [python.org](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** in the first window of the installer.

### 2 · Get the lab kit {3 min}

1. Download <a href="downloads/gravity-grove.zip">gravity-grove.zip</a>.
2. Unzip it into a folder you can find again, such as your home folder. On Windows, right-click the file and choose **Extract All**. Don't work inside the zip.
3. In the terminal, go into the folder:

```
cd gravity-grove
```

**You should see:** the file `park.py` when you type `dir` (Windows) or `ls` (Mac, Linux).

**Why:** every command in the course starts with `python park.py`, and it only works in this folder.

### 3 · Ask the doctor {2 min}

```
python park.py doctor
```

**You should see:** four lines with `ok`, then `Ready.`

### 4 · Open the Control Room {3 min}

```
python park.py start
```

Leave this terminal open. Open a **second** terminal in the same folder and type:

```
python park.py run saturday
```

**You should see:** a dashboard in your browser at `http://localhost:8790`, and guests appearing in it.

To stop the Control Room, press <kbd>Ctrl</kbd> + <kbd>C</kbd> in the first terminal.

## If something goes wrong

| You see | Do this |
|---|---|
| `python` is not recognized | Try `python3`, or `py` on Windows. If none works, install Python |
| Can't open file `park.py` | You're in the wrong folder. `cd` into `gravity-grove`. Some unzip tools make a folder inside a folder |
| Address already in use | Another program uses the port. `python park.py start --port 8791`, then open `http://localhost:8791` |
| The page doesn't open by itself | Type `http://localhost:8790` into your browser |
| Anything else | Send your instructor a screenshot of `python park.py doctor` before class |

> [!TIP]
> Two windows side by side work best: this site in one, your editor and terminal in the other. The Control Room refreshes by itself.

## What you should know already

- **Basic Python:** functions, dictionaries, lists, `if`, `for`, `raise`. No frameworks.
- **A little SQL** for Lab 5: `INSERT`, `SELECT`, `UPDATE`. The lab gives you the unusual parts.
- **What an agent is:** a language model that can call tools in a loop until it has an answer.

You don't need machine learning, and you don't need to have run anything in production before.

## Words you will use every hour

| Command | What it does |
|---|---|
| `python park.py run saturday` | Plays a scene from a clean start |
| `python park.py check 1` | Inspects your work for Lab 1 |
| `python park.py reset` | Empties the park. Your code and stickers stay |
| `python park.py help` | Lists everything |

**Next:** [Lab 1 · The Smile Score](lab01.html), together, on the first morning.
