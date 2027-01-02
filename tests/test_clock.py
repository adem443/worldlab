"""Voice and counter of a V2 cut must agree, and time must not run backwards."""
import json, unittest
from worldlab.v2 import clock


def cut(at, text, t0=0.0, sid="a"):
    w = [[x, t0 + .5 + i * .5, t0 + .95 + i * .5] for i, x in enumerate(text.split())]; end = t0 + 1.5 + .5 * len(w)
    return {"id": sid, "start": t0, "end": end}, {"shot": sid, "words": w, "start": t0 + .5, "end": end - .5}, {"at": at}


def errors(*c): return clock.check({"edit": {"hud": {s["id"]: h for s, _, h in c}}}, {"shots": [s for s, _, _ in c], "lines": [l for _, l, _ in c]})


class Clock(unittest.TestCase):
    def test_numbers(self):
        for s, n in (("three hundred only fifty-seven", 300), ("thirty-seven somebody", 37), ("a thousand", None), ("twenty-three thousand four hundred and two", 23402)): self.assertEqual(clock.number(s.split()), n, s)
    def test_agreement(self): self.assertEqual(errors(cut([["start", 290], ["three", 300], ["left", 300], ["end", 900]], "In year three hundred, few people are left. It grows.")), [])
    def test_wrong_year(self): self.assertTrue(errors(cut([["start", 290], ["end", 1000]], "In the year three hundred, few people are left now.")))
    def test_backwards(self): self.assertTrue(errors(cut([["start", 1], ["end", 40]], "Here they live."), cut([["start", 36], ["end", 36]], "They reap.", 10, "b")))
    def test_unknown_word(self): self.assertRaises(ValueError, errors, cut([["start", 1], ["river", 9]], "Here they live."))


if __name__ == "__main__": unittest.main()
