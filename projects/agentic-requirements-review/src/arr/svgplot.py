W, H, L, R, T, B = 900, 460, 70, 20, 40, 120


def bar_plot(path, title, labels, values):
    n = len(values); bw = (W - L - R) / n
    fy = lambda v: H - B - v * (H - T - B)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, sans-serif" font-size="12"><rect width="{W}" height="{H}" fill="#fff"/>',
         f'<text x="{L}" y="24" font-size="15" font-weight="bold" fill="#111827">{title}</text>']
    for k in range(6):
        v = k / 5; o.append(f'<line x1="{L}" y1="{fy(v):.1f}" x2="{W-R}" y2="{fy(v):.1f}" stroke="#e5e7eb"/><text x="{L-8}" y="{fy(v)+4:.1f}" text-anchor="end" fill="#374151">{v:.1f}</text>')
    for i, (lab, v) in enumerate(zip(labels, values)):
        x = L + i * bw + bw * 0.15
        o.append(f'<rect x="{x:.1f}" y="{fy(v):.1f}" width="{bw*0.7:.1f}" height="{H-B-fy(v):.1f}" fill="#0f766e"/><text x="{x+bw*0.35:.1f}" y="{fy(v)-5:.1f}" text-anchor="middle" fill="#111827">{v:.2f}</text>')
        o.append(f'<text x="{x+bw*0.35:.1f}" y="{H-B+16}" text-anchor="end" transform="rotate(-35 {x+bw*0.35:.1f} {H-B+16})" fill="#374151">{lab}</text>')
    o.append(f'<line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#374151"/></svg>')
    open(path, "w").write("\n".join(o))
