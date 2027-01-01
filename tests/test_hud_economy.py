import unittest
from unittest import mock
from PIL import Image
from worldlab.edit import assemble


class HudEconomy(unittest.TestCase):
    def test_counter_reads_the_month_it_shows(self):
        """stats.json starts one month before the gift, so row number and month differ by one."""
        st = [dict(m=i - 1, work=i / 10, food=100 + i, wage=0, gini=0) for i in range(5)]; said = []
        with mock.patch.object(assemble, "shadow_text", lambda im, xy, t, *a, **k: said.append(t)):
            assemble.hud_economy(Image.new("RGBA", (480, 270)), 3, 2.9, st, dict(months=[2, 2], rows=["work", "food"], old=st[0]), 1)
        self.assertIn("2", said); self.assertIn("30%", said); self.assertIn("$103", said)


if __name__ == "__main__":
    unittest.main()
