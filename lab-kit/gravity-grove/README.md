# Gravity Grove

Pip answers guests and pays refunds. You keep the ride running.

```
python park.py doctor     check this laptop
python park.py start      open the Control Room (leave this window open)
python park.py run saturday
python park.py help
```

Use `python3` instead of `python` if your machine needs it. Python 3.9 or newer, nothing to install.

| Folder | What it is | Touch it? |
|---|---|---|
| `service/` | Pip's service | Yes, this is yours |
| `releases/`, `suite/` | release manifests and checks | Lab 9 |
| `policies/`, `scenarios/` | refund policy, guests | Read only |
| `grove/` | the simulated park and the checks | Read only |
| `data/` | the two databases, made when you run something | `python park.py reset` empties it |

`live.py` is an optional demo with a real model. No lab needs it. Not verified in our dry run.

Everything here is fictional: park, people, orders, payment company.
