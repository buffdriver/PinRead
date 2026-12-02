import unittest
from compat_output import render_transformers


class CompatibilityOutputTests(unittest.TestCase):
    def test_transformers_exact_text(self):
        extra = []
        for faction, names in [('Autobot', 'ABC'), ('Decepticon', 'DEF')]:
            for i in range(5):
                label = f'{faction} Grand Champion' if i == 0 else f'{faction} #{i}'
                extra.append(dict(label=label, initials=names, score=12345678-i*1000000))
        result = dict(extra=extra, modes=[dict(label='Combo Champion', initials='XYZ', score=21, formatted='21 combos'), dict(label='Best Combo Champion', initials='XYZ', score=6, formatted='6-way')])
        expected = ('AUTOBOT\nGRAND CHAMPION\nABC        12,345,678\n\n'
                    'AUTOBOT\nHIGH SCORES\n#1 ABC        11,345,678\n#2 ABC        10,345,678\n#3 ABC         9,345,678\n#4 ABC         8,345,678\n\n'
                    'DECEPTICON\nGRAND CHAMPION\nDEF        12,345,678\n\n'
                    'DECEPTICON\nHIGH SCORES\n#1 DEF        11,345,678\n#2 DEF        10,345,678\n#3 DEF         9,345,678\n#4 DEF         8,345,678\n\n'
                    'COMBO CHAMPION\nXYZ   21 COMBOS\n\nBEST COMBO CHAMPION\nXYZ   6-WAY')
        self.assertEqual(render_transformers(result), expected)
