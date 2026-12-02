"""Text interface for verified named score cards, separate from decoding."""


def render_transformers(result):
    sections = []
    entries = {row['label']: row for row in result['extra']}
    for faction in ('Autobot', 'Decepticon'):
        def line(row):
            return f"{row['initials']:<3}{row['score']:>18,}"
        sections.append(f'{faction.upper()}\nGRAND CHAMPION\n' + line(entries[f'{faction} Grand Champion']))
        sections.append(f'{faction.upper()}\nHIGH SCORES\n' + '\n'.join(
            f'#{i} ' + line(entries[f'{faction} #{i}']) for i in range(1, 5)))
    for row in result.get('modes', []):
        value = row.get('formatted') or (f"{row['score']:,}" if row['score'] is not None else '')
        sections.append(row['label'].upper() + '\n' + '   '.join(x for x in (row['initials'], value.upper()) if x))
    return '\n\n'.join(sections)
