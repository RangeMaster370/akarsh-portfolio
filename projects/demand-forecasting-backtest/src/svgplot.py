W, H = 900, 460
C = ["#0f766e", "#1e3a8a", "#b45309", "#6b7280", "#7c3aed"]

def bar_plot(path, title, labels, values, errs=None, ylabel=""):
    L, R, T, B = 70, 20, 40, 70; hi = max(v + (e or 0) for v, e in zip(values, errs or [0] * len(values))) * 1.15
    n = len(values); bw = (W - L - R) / n; fy = lambda v: H - B - v / hi * (H - T - B)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, sans-serif" font-size="13"><rect width="{W}" height="{H}" fill="#fff"/>',
         f'<text x="{L}" y="24" font-size="15" font-weight="bold" fill="#111827">{title}</text>']
    for k in range(6):
        v = hi * k / 5; o.append(f'<line x1="{L}" y1="{fy(v):.1f}" x2="{W-R}" y2="{fy(v):.1f}" stroke="#e5e7eb"/><text x="{L-8}" y="{fy(v)+4:.1f}" text-anchor="end" fill="#374151">{v:.2f}</text>')
    for i, (lab, v) in enumerate(zip(labels, values)):
        x = L + i * bw + bw * 0.2; cx = x + bw * 0.3
        o.append(f'<rect x="{x:.1f}" y="{fy(v):.1f}" width="{bw*0.6:.1f}" height="{H-B-fy(v):.1f}" fill="{C[i%5]}"/><text x="{cx:.1f}" y="{fy(v)-6:.1f}" text-anchor="middle" fill="#111827">{v:.2f}</text><text x="{cx:.1f}" y="{H-B+20}" text-anchor="middle" fill="#374151">{lab}</text>')
        if errs and errs[i]: o.append(f'<line x1="{cx:.1f}" y1="{fy(v-errs[i]):.1f}" x2="{cx:.1f}" y2="{fy(v+errs[i]):.1f}" stroke="#111827"/>')
    o.append(f'<text x="16" y="{(T+H-B)/2}" transform="rotate(-90 16 {(T+H-B)/2})" text-anchor="middle" fill="#111827">{ylabel}</text><line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#374151"/></svg>')
    open(path, "w").write("\n".join(o))

def forecast_plot(path, title, train_tail, actual, curves, band=None):
    """train_tail, actual: arrays; curves: [(label, array)]; band: (lo, hi, label)."""
    L, R, T, B = 70, 20, 40, 60; n0 = len(train_tail); n1 = len(actual)
    allv = list(train_tail) + list(actual) + [v for _, c in curves for v in c] + (list(band[0]) + list(band[1]) if band else [])
    lo_, hi_ = min(allv) * 0.95, max(allv) * 1.05; fx = lambda i: L + i / (n0 + n1 - 1) * (W - L - R); fy = lambda v: H - B - (v - lo_) / (hi_ - lo_) * (H - T - B)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, sans-serif" font-size="13"><rect width="{W}" height="{H}" fill="#fff"/>',
         f'<text x="{L}" y="24" font-size="15" font-weight="bold" fill="#111827">{title}</text>']
    for k in range(6):
        v = lo_ + (hi_ - lo_) * k / 5; o.append(f'<line x1="{L}" y1="{fy(v):.1f}" x2="{W-R}" y2="{fy(v):.1f}" stroke="#e5e7eb"/><text x="{L-8}" y="{fy(v)+4:.1f}" text-anchor="end" fill="#374151">{v:.0f}</text>')
    if band:
        pts = [f"{fx(n0+i):.1f},{fy(v):.1f}" for i, v in enumerate(band[1])] + [f"{fx(n0+i):.1f},{fy(v):.1f}" for i, v in reversed(list(enumerate(band[0])))]
        o.append(f'<polygon points="{" ".join(pts)}" fill="#0f766e" fill-opacity="0.15"/>')
    o.append(f'<polyline points="{" ".join(f"{fx(i):.1f},{fy(v):.1f}" for i, v in enumerate(list(train_tail) + list(actual)))}" fill="none" stroke="#111827" stroke-width="1.8"/>')
    for k, (lab, c) in enumerate(curves):
        col = C[k % 5]; o.append(f'<polyline points="{" ".join(f"{fx(n0+i):.1f},{fy(v):.1f}" for i, v in enumerate(c))}" fill="none" stroke="{col}" stroke-width="2.2"/><line x1="{W-300}" y1="{T+6+k*18}" x2="{W-276}" y2="{T+6+k*18}" stroke="{col}" stroke-width="2.2"/><text x="{W-270}" y="{T+10+k*18}" fill="#111827">{lab}</text>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-22}" text-anchor="middle" fill="#111827">week (black: observed, shaded: 80 % interval of the first curve)</text><line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#374151"/></svg>')
    open(path, "w").write("\n".join(o))
