"""Draw actual model samples. One chart per limiting case, no graphics dependencies."""
from dataclasses import replace
from model import transfer


def draw(low, high):
    a, b, delayed = [], [], []
    ra = transfer(low, record=a)
    rb = transfer(high, record=b)
    fail = transfer(replace(high, boost_lag_us=10000, loop=.120), record=delayed)
    assert fail['result'] == 'bus window'
    ink, muted, teal, blue, red = '#102940', '#425c73', '#007666', '#1d5dab', '#b43f21'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="838" viewBox="0 0 1200 838">',
           '<title>Module 1 to bus transfer at 11 V loaded battery posts</title>',
           '<rect width="1200" height="838" fill="#f4f7fa"/>',
           '<g font-family="DejaVu Sans, sans-serif">']

    def label(x, y, body, size=14, color=ink, bold=False, anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
                   f'font-weight="{700 if bold else 400}">{body}</text>')

    def line(x0, y0, x1, y1, color, dash='none'):
        svg.append(f'<path d="M{x0:.2f} {y0:.2f}L{x1:.2f} {y1:.2f}" '
                   f'stroke="{color}" stroke-width="1.4" stroke-dasharray="{dash}"/>')

    label(34, 37, 'MODULAR UPS    /    AUXILIARY POWER', 14, teal, True)
    label(1166, 37, 'MODEL ONLY    /    ENGINEERING HOLD', 14, red, True, 'end')
    label(34, 84, 'Module 1 to 48 V bus transfer', 34, ink, True)
    label(34, 117, '11 V loaded battery  ·  60.12 W auxiliary demand  ·  80% conversion efficiency  ·  32.64 mF head bank', 18, muted)
    for x in (30, 610):
        svg.append(f'<rect x="{x}" y="145" width="560" height="378" rx="9" fill="white"/>')
    svg.append('<rect x="30" y="545" width="1140" height="240" rx="9" fill="white"/>')

    def axes(x, y, w, h, scale, end, xs, floor, top, ys, trip=None):
        xx = lambda t: x + w*t/(end*scale)
        yy = lambda v: y + h*(top-v)/(top-floor)
        for tick in xs:
            xpos = xx(tick*scale)
            line(xpos, y, xpos, y+h, '#ecf1f5')
            label(xpos, y+h+22, tick, 13, muted, anchor='middle')
        for v in ys:
            color = red if v == trip else muted
            line(x, yy(v), x+w, yy(v), color if v == trip else '#d6e0e8', '4 3' if v == trip else 'none')
            label(x-12, yy(v)+5, v, 13, color, anchor='end')
        return xx, yy

    def series(x, y, data, column, color, dash='none', stop=20000):
        last = -20
        points = []
        for row in data:
            t, v = row[0], row[column]
            if t > stop:
                break
            coord = x(t)
            if coord-last >= 1.5 or row == data[-1]:
                points.append(f'{coord:.1f},{y(v):.1f}')
                last = coord
        svg.append(f'<polyline points="{" ".join(points)}" stroke="{color}" fill="none" '
                   f'stroke-width="3" stroke-dasharray="{dash}" stroke-linejoin="round"/>')

    label(56, 180, 'Converter input during the open interval', 20, bold=True)
    label(56, 206, '576 µF minimum input bank  ·  9 V operating floor', 15, muted)
    x, y = axes(94, 236, 462, 184, 1, 200, (0, 50, 100, 150, 200), 8.9, 10.6, (9., 9.5, 10., 10.5), 9.)
    series(x, y, a, 1, teal, stop=200)
    label(324, 468, 'Elapsed time (µs)', 14, muted, anchor='middle')
    label(56, 501, f"Minimum {ra['min_input_V']:.3f} V at 50 µs", 17, teal, True)
    label(636, 180, 'Bus voltage during capacitor recharge', 20, bold=True)
    label(636, 206, '884 µF input trial  ·  46 V operating floor', 15, muted)
    x, y = axes(666, 236, 470, 184, 1000, 20, (0, 5, 10, 15, 20), 45.7, 48.5, (46., 46.5, 47., 47.5, 48.), 46.)
    series(x, y, delayed, 2, red, '6 5')
    series(x, y, b, 2, blue)
    label(902, 468, 'Elapsed time (ms)', 14, muted, anchor='middle')
    label(636, 501, f"2 ms  ·  80 mΩ   {rb['min_bus_V']:.3f} V min", 16, blue, True)
    label(1138, 501, '10 ms lag + 120 mΩ', 16, red, True, 'end')
    label(56, 581, 'Current drawn from the bus  /  A', 19, bold=True)
    label(1138, 581, '884 µF trial  ·  9 A limit  ·  2 ms command lag', 15, muted, anchor='end')
    x, y = axes(94, 605, 1042, 117, 1000, 20, (0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20), 0, 10, (0, 3, 6, 9))
    series(x, y, b, 3, blue)
    label(x(rb['bypass_ms']*1000)-26, 636, 'Resistor bypass', 14, muted, True, 'end')
    line(x(rb['bypass_ms']*1000)-20, 633, x(rb['bypass_ms']*1000)-4, 633, muted)
    label(614, 768, 'Elapsed time (ms)', 14, muted, anchor='middle')
    label(32, 816, 'Input and bus minima occur at different capacitances. Output regulation, clock continuity and device survival require measurement.', 14, muted)
    return '\n'.join(svg+['</g>', '</svg>', ''])
