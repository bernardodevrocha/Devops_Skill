"""Gera os diagramas de teste como SVG (renderizados depois para PNG pelo Chrome headless)."""
import math
import os
import sys
from html import escape

OUT = sys.argv[1]

THEMES = {
    "light": dict(bg="#ffffff", fg="#1f2328", box="#f3f6fb", stroke="#3b5b92", group="#8a94a6", arrow="#44546a", labelbg="#ffffff"),
    "dark": dict(bg="#121212", fg="#d6deeb", box="#17395c", stroke="#5aa0e6", group="#5aa0e6", arrow="#9b6bd6", labelbg="#121212"),
}
SANS = "Segoe UI, Arial, sans-serif"
HAND = "Segoe Print, Comic Sans MS, cursive"


def text_block(x, y, label, size, color, font, anchor="middle", weight="normal"):
    lines = label.split("\n")
    lh = size * 1.25
    y0 = y - (len(lines) - 1) * lh / 2
    out = []
    for i, ln in enumerate(lines):
        out.append(
            f'<text x="{x}" y="{y0 + i * lh}" font-family="{font}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" dominant-baseline="middle" font-weight="{weight}">{escape(ln)}</text>'
        )
    return "\n".join(out)


def clip(box, tx, ty):
    """Ponto na borda da caixa em direção a (tx, ty)."""
    cx, cy = box["cx"], box["cy"]
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    if box["shape"] == "circle":
        d = math.hypot(dx, dy)
        return cx + dx / d * box["r"], cy + dy / d * box["r"]
    hw, hh = box["w"] / 2, box["h"] / 2
    s = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return cx + dx * s, cy + dy * s


def render(spec):
    t = THEMES[spec.get("theme", "light")]
    font = spec.get("font", SANS)
    w, h = spec["size"]
    boxes = {}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>',
             f'<defs><marker id="a" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto">'
             f'<path d="M0,0 L12,6 L0,12 z" fill="{t["arrow"]}"/></marker></defs>']
    arrows = []
    for el in spec["els"]:
        kind = el[0]
        if kind == "group":
            _, x, y, gw, gh, label, color, dashed = el
            color = color or t["group"]
            dash = ' stroke-dasharray="8 6"' if dashed else ""
            parts.append(f'<rect x="{x}" y="{y}" width="{gw}" height="{gh}" rx="14" fill="none" stroke="{color}" stroke-width="2"{dash}/>')
            parts.append(text_block(x + 14, y + 18, label, el_size(spec, 15), color, font, anchor="start", weight="bold"))
        elif kind == "box":
            _, bid, x, y, bw, bh, label = el[:7]
            opt = el[7] if len(el) > 7 else {}
            shape = opt.get("shape", "rect")
            fill = opt.get("fill", t["box"])
            stroke = opt.get("stroke", t["stroke"])
            size = opt.get("size", el_size(spec, 15))
            color = opt.get("color", t["fg"])
            if shape == "circle":
                r = bw / 2
                cx, cy = x + r, y + r
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
                boxes[bid] = dict(shape="circle", cx=cx, cy=cy, r=r)
            elif shape == "diamond":
                cx, cy = x + bw / 2, y + bh / 2
                parts.append(f'<polygon points="{cx},{y} {x + bw},{cy} {cx},{y + bh} {x},{cy}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
                boxes[bid] = dict(shape="rect", cx=cx, cy=cy, w=bw * 0.62, h=bh * 0.62)
            elif shape == "cyl":
                cx, cy = x + bw / 2, y + bh / 2
                e = 10
                parts.append(f'<path d="M{x},{y + e} a{bw / 2},{e} 0 0,0 {bw},0 v{bh - 2 * e} a{bw / 2},{e} 0 0,1 {-bw},0 z" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
                parts.append(f'<ellipse cx="{cx}" cy="{y + e}" rx="{bw / 2}" ry="{e}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
                boxes[bid] = dict(shape="rect", cx=cx, cy=cy, w=bw, h=bh)
            else:
                parts.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
                boxes[bid] = dict(shape="rect", cx=x + bw / 2, cy=y + bh / 2, w=bw, h=bh)
            b = boxes[bid]
            parts.append(text_block(b["cx"], b["cy"] + (4 if shape == "cyl" else 0), label, size, color, font))
        elif kind == "note":
            _, x, y, label = el[:4]
            opt = el[4] if len(el) > 4 else {}
            parts.append(text_block(x, y, label, opt.get("size", el_size(spec, 14)), opt.get("color", t["fg"]), font,
                                    anchor=opt.get("anchor", "start"), weight=opt.get("weight", "normal")))
        elif kind == "arrow":
            arrows.append(el)
    for el in arrows:
        _, a, b, label = el[:4]
        opt = el[4] if len(el) > 4 else {}
        A, B = boxes[a], boxes[b]
        x1, y1 = clip(A, B["cx"], B["cy"])
        x2, y2 = clip(B, A["cx"], A["cy"])
        color = opt.get("color", t["arrow"])
        width = opt.get("width", 2)
        dash = ' stroke-dasharray="6 5"' if opt.get("dashed") else ""
        both = ' marker-start="url(#a)"' if opt.get("both") else ""
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{dash}{both} marker-end="url(#a)"/>')
        if label:
            mx, my = (x1 + x2) / 2 + opt.get("dx", 0), (y1 + y2) / 2 + opt.get("dy", 0)
            size = opt.get("size", el_size(spec, 13))
            lines = label.split("\n")
            lw = max(len(l) for l in lines) * size * 0.58 + 10
            lh = len(lines) * size * 1.25 + 6
            parts.append(f'<rect x="{mx - lw / 2:.1f}" y="{my - lh / 2:.1f}" width="{lw:.1f}" height="{lh:.1f}" fill="{t["labelbg"]}" opacity="0.92"/>')
            parts.append(text_block(mx, my, label, size, opt.get("tcolor", t["fg"]), font))
    parts.append("</svg>")
    return "\n".join(parts)


def el_size(spec, default):
    return spec.get("scale", 1) * default


C = "circle"
SPECS = {}

# ---------- T01: AWS bem feita ----------
SPECS["t01-aws-producao"] = dict(theme="light", size=(1560, 820), els=[
    ("group", 470, 40, 920, 760, "Região us-east-1", "#e07b00", False),
    ("group", 490, 80, 700, 700, "VPC 10.0.0.0/16", "#2e7d32", False),
    ("group", 510, 120, 320, 640, "AZ us-east-1a", None, True),
    ("group", 850, 120, 320, 640, "AZ us-east-1b", None, True),
    ("box", "users", 30, 345, 80, 80, "Usuários", dict(shape=C)),
    ("box", "r53", 140, 250, 120, 50, "Route 53"),
    ("box", "cf", 140, 450, 150, 60, "CloudFront\n+ AWS WAF"),
    ("box", "alb", 600, 160, 480, 45, "Application Load Balancer (subnets públicas a/b)"),
    ("box", "nata", 530, 225, 120, 36, "NAT GW a"),
    ("box", "natb", 1040, 225, 120, 36, "NAT GW b"),
    ("box", "ta", 560, 310, 200, 60, "ECS Fargate\nAPI (task a)"),
    ("box", "tb", 900, 310, 200, 60, "ECS Fargate\nAPI (task b)"),
    ("note", 770, 395, "Auto Scaling 2–10 tasks", dict(size=13, anchor="middle")),
    ("box", "worker", 900, 440, 200, 50, "Worker e-mails\n(ECS Fargate)"),
    ("box", "rdsa", 560, 560, 200, 60, "RDS Postgres\nprimário", dict(shape="cyl")),
    ("box", "rdsb", 900, 560, 200, 60, "RDS standby\n(Multi-AZ)", dict(shape="cyl")),
    ("box", "redis", 740, 680, 200, 55, "ElastiCache Redis\n(2 nós, failover)"),
    ("box", "s3", 1210, 120, 160, 50, "S3 (assets)\nvia VPC endpoint"),
    ("box", "sm", 1210, 205, 160, 45, "Secrets Manager"),
    ("box", "sqs", 1210, 310, 160, 50, "SQS e-mails\n+ DLQ"),
    ("box", "cw", 1210, 410, 160, 50, "CloudWatch\n+ X-Ray"),
    ("box", "bkp", 1210, 560, 160, 50, "AWS Backup\n(diário, 35 dias)"),
    ("box", "bkp2", 1410, 560, 135, 55, "Cópia\nus-west-2"),
    ("arrow", "users", "r53", "DNS"),
    ("arrow", "users", "cf", "HTTPS 443"),
    ("arrow", "cf", "alb", "HTTPS 443", dict(dy=-10)),
    ("arrow", "alb", "ta", "HTTP 8080"),
    ("arrow", "alb", "tb", "HTTP 8080"),
    ("arrow", "ta", "rdsa", "5432 TLS", dict(dy=-40)),
    ("arrow", "tb", "rdsa", "5432 TLS", dict(dx=-30, dy=-45)),
    ("arrow", "rdsa", "rdsb", "replicação síncrona"),
    ("arrow", "ta", "redis", "6379 TLS", dict(dy=-35)),
    ("arrow", "tb", "redis", ""),
    ("arrow", "ta", "nata", "egress"),
    ("arrow", "tb", "sqs", "eventos"),
    ("arrow", "sqs", "worker", ""),
    ("arrow", "tb", "s3", "", dict(dashed=True)),
    ("arrow", "tb", "sm", "segredos", dict(dashed=True)),
    ("arrow", "worker", "cw", "logs/métricas", dict(dashed=True, dx=30, dy=-14)),
    ("arrow", "rdsb", "bkp", "snapshots", dict(dashed=True)),
    ("arrow", "bkp", "bkp2", "cópia\ndiária", dict(dashed=True)),
])

# ---------- T02: k3s em nó único ----------
SPECS["t02-k3s-no-unico"] = dict(theme="dark", font=HAND, size=(1400, 800), els=[
    ("box", "inet", 40, 340, 100, 100, "Internet", dict(shape=C, fill="#121212")),
    ("group", 230, 50, 1140, 720, "VM única — Hetzner CX32 (4 vCPU / 8 GB)", "#e08a1e", False),
    ("box", "ip", 255, 360, 150, 60, "IP público\n:80 :443", dict(fill="#2a2a2a", stroke="#e08a1e")),
    ("group", 440, 100, 900, 640, "k3s (1 nó: server + agent)", "#5aa0e6", False),
    ("box", "cert", 470, 170, 180, 55, "cert-manager\n(Let's Encrypt)"),
    ("box", "ing", 470, 360, 180, 60, "ingress-nginx"),
    ("box", "app", 720, 250, 230, 75, "app (Deployment)\n3 réplicas"),
    ("box", "cron", 720, 430, 230, 65, "CronJob\nrelatorio-diario 03:00"),
    ("box", "pg", 1020, 190, 280, 85, "postgres (StatefulSet)\nvolume: hostPath /data/pg", dict(shape="cyl", fill="#0f3d1f", stroke="#3fa35b")),
    ("box", "redis", 1020, 350, 280, 65, "redis (sessões)\nsem persistência"),
    ("box", "mon", 1020, 480, 280, 70, "prometheus + grafana\n(mesmo nó)"),
    ("note", 470, 650, "deploy: kubectl apply pelo meu notebook", dict(size=16, color="#e0c080")),
    ("arrow", "inet", "ip", ""),
    ("arrow", "ip", "ing", ""),
    ("arrow", "ing", "app", "HTTP"),
    ("arrow", "cert", "ing", "certificados", dict(dashed=True)),
    ("arrow", "app", "pg", "5432"),
    ("arrow", "app", "redis", "sessões"),
    ("arrow", "cron", "pg", ""),
    ("arrow", "mon", "app", "scrape", dict(dashed=True)),
])

# ---------- T04: lojinha WordPress (iniciante) ----------
SPECS["t04-lojinha-wordpress"] = dict(theme="light", font=HAND, size=(1350, 680), els=[
    ("box", "cli", 40, 240, 120, 120, "Cliente\n(navegador)", dict(shape=C)),
    ("group", 330, 60, 720, 480, "VPS Hostinger (2 GB RAM)", "#7a3fb0", False),
    ("group", 360, 120, 660, 390, "docker-compose", None, True),
    ("box", "wp", 400, 240, 260, 95, "WordPress + WooCommerce\nporta 80"),
    ("box", "db", 730, 240, 240, 95, "MySQL 5.7", dict(shape="cyl")),
    ("note", 730, 380, "porta 3306 aberta\n(pra eu acessar do DBeaver)", dict(size=15, color="#b00020")),
    ("box", "eu", 1170, 240, 120, 120, "Eu\n(DBeaver)", dict(shape=C)),
    ("note", 360, 600, "backup: faço quando lembro (copio a pasta pro meu PC)", dict(size=17)),
    ("arrow", "cli", "wp", "http://minhaloja.com.br", dict(dy=-18)),
    ("arrow", "wp", "db", ""),
    ("arrow", "eu", "db", "3306"),
])

# ---------- T05: ilegível (será degradado depois) ----------
SPECS["t05-ilegivel"] = dict(theme="light", size=(1400, 700), els=[
    ("note", 40, 40, "região sa-east-1", dict(size=10)),
    ("box", "u", 40, 300, 90, 90, "Usuários", dict(shape=C, size=11)),
    ("box", "cf", 190, 310, 130, 70, "CloudFront", dict(size=11)),
    ("box", "apigw", 380, 295, 220, 100, "API Gateway", dict(size=26)),
    ("box", "l1", 680, 160, 220, 100, "Lambda\norders-svc", dict(size=24)),
    ("box", "ddb", 1000, 80, 200, 90, "DynamoDB\ntbl_orders", dict(shape="cyl", size=11)),
    ("box", "q", 680, 450, 220, 90, "Fila\nq-faturamento", dict(size=24)),
    ("box", "l2", 1000, 450, 200, 90, "Lambda\nbilling-worker", dict(size=11)),
    ("box", "rds", 1000, 280, 200, 90, "MySQL\nfaturamento", dict(shape="cyl", size=11)),
    ("arrow", "u", "cf", "HTTPS", dict(size=9)),
    ("arrow", "cf", "apigw", "", ),
    ("arrow", "apigw", "l1", "invoke", dict(size=9)),
    ("arrow", "l1", "ddb", "", ),
    ("arrow", "l1", "q", "async", dict(size=9)),
    ("arrow", "q", "l2", "", ),
    ("arrow", "l2", "rds", "", ),
])

# ---------- T07: híbrido on-prem + AWS ----------
SPECS["t07-hibrido-onprem-aws"] = dict(theme="light", size=(1640, 800), els=[
    ("group", 40, 100, 420, 580, "Datacenter on-prem — São Paulo", "#555555", False),
    ("box", "ora", 60, 190, 180, 95, "Oracle 19c RAC\n(2 nós)", dict(shape="cyl")),
    ("box", "ad", 265, 200, 180, 75, "Active Directory\n(LDAP)"),
    ("box", "fw", 90, 490, 320, 70, "Firewall Fortigate\n(1 appliance)"),
    ("group", 620, 50, 880, 720, "AWS sa-east-1", "#e07b00", False),
    ("group", 645, 90, 830, 660, "VPC 10.20.0.0/16", "#2e7d32", False),
    ("box", "vgw", 670, 490, 200, 60, "Virtual Private\nGateway"),
    ("box", "alb", 960, 120, 240, 50, "ALB (público)"),
    ("group", 900, 200, 550, 300, "EKS — 3 nós (AZ a / b / c)", "#3b5b92", True),
    ("box", "portal", 930, 260, 220, 60, "pods: portal-cliente"),
    ("box", "api", 1200, 260, 220, 60, "pods: api-contratos"),
    ("box", "batch", 1200, 400, 220, 60, "pods: batch-noturno"),
    ("box", "nat", 930, 580, 220, 55, "NAT Gateway\n(1, AZ a)"),
    ("box", "s3", 1200, 680, 220, 50, "S3 (documentos)"),
    ("box", "cli", 1530, 110, 90, 90, "Clientes", dict(shape=C)),
    ("arrow", "cli", "alb", "HTTPS"),
    ("arrow", "alb", "portal", ""),
    ("arrow", "alb", "api", ""),
    ("arrow", "portal", "api", "REST"),
    ("arrow", "api", "vgw", "JDBC 1521", dict(dx=60, dy=-25)),
    ("arrow", "portal", "vgw", "LDAP 389", dict(dx=-20)),
    ("arrow", "vgw", "fw", "VPN IPsec (1 túnel)", dict(width=4, color="#b00020", tcolor="#b00020", size=15)),
    ("arrow", "fw", "ora", "", dict(dx=0)),
    ("arrow", "fw", "ad", ""),
    ("arrow", "batch", "nat", "egress internet"),
    ("arrow", "batch", "s3", ""),
])

# ---------- T09: GCP (sim ou não) ----------
SPECS["t09-gcp-sim-ou-nao"] = dict(theme="dark", size=(1400, 760), els=[
    ("box", "u", 30, 320, 100, 100, "Usuários", dict(shape=C, fill="#121212")),
    ("box", "lb", 180, 330, 210, 80, "Cloud Load Balancing\n(HTTPS global)"),
    ("group", 440, 120, 430, 520, "GKE Autopilot (regional, southamerica-east1)", "#4caf50", False),
    ("box", "api", 490, 220, 330, 70, "api (Deployment, HPA 3–20)"),
    ("box", "worker", 490, 470, 330, 70, "worker (Pub/Sub pull)"),
    ("box", "sql", 960, 180, 380, 90, "Cloud SQL Postgres\n(zonal, sem HA)", dict(shape="cyl", fill="#3a1f1f", stroke="#e57373")),
    ("box", "redis", 960, 330, 380, 70, "Memorystore Redis\n(Basic tier) — sessões"),
    ("box", "ps", 490, 345, 330, 60, "Pub/Sub: pedidos"),
    ("box", "gcs", 960, 470, 380, 70, "Cloud Storage\n(notas fiscais)"),
    ("box", "obs", 960, 600, 380, 60, "Cloud Logging + Monitoring"),
    ("note", 960, 140, "backups automáticos do Cloud SQL: ativados", dict(size=14, color="#e0c080")),
    ("arrow", "u", "lb", ""),
    ("arrow", "lb", "api", "HTTPS"),
    ("arrow", "api", "sql", "5432"),
    ("arrow", "api", "redis", ""),
    ("arrow", "api", "ps", "publica"),
    ("arrow", "ps", "worker", ""),
    ("arrow", "worker", "sql", "", dict(dashed=True)),
    ("arrow", "worker", "gcs", "XML/PDF"),
    ("arrow", "worker", "obs", "", dict(dashed=True)),
])

# ---------- T10: multi-região "active-active" ----------
SPECS["t10-multi-regiao-aurora"] = dict(theme="light", size=(1540, 820), els=[
    ("note", 40, 40, "ACTIVE-ACTIVE — RPO 0 / RTO < 1 min", dict(size=22, weight="bold", color="#b00020")),
    ("box", "r53", 610, 70, 320, 60, "Route 53\n(latency routing + health checks)"),
    ("group", 40, 160, 620, 620, "Região us-east-1", "#e07b00", False),
    ("group", 880, 160, 620, 620, "Região eu-west-1", "#e07b00", False),
    ("box", "alb1", 230, 210, 240, 50, "ALB"),
    ("box", "eks1", 180, 300, 340, 70, "EKS — core-banking\n(6 pods)"),
    ("box", "au1", 330, 560, 260, 90, "Aurora PostgreSQL\nGlobal DB — WRITER", dict(shape="cyl")),
    ("box", "dd1", 70, 430, 240, 80, "DynamoDB\nGlobal Tables (sessões)"),
    ("box", "s31", 70, 700, 240, 50, "S3 (extratos)"),
    ("box", "alb2", 1070, 210, 240, 50, "ALB"),
    ("box", "eks2", 1020, 300, 340, 70, "EKS — core-banking\n(6 pods)"),
    ("box", "au2", 950, 560, 260, 90, "Aurora PostgreSQL\nGlobal DB — WRITER", dict(shape="cyl")),
    ("box", "dd2", 1230, 430, 240, 80, "DynamoDB\nGlobal Tables (sessões)"),
    ("box", "s32", 1230, 700, 240, 50, "S3 (extratos)"),
    ("arrow", "r53", "alb1", ""),
    ("arrow", "r53", "alb2", ""),
    ("arrow", "alb1", "eks1", ""),
    ("arrow", "alb2", "eks2", ""),
    ("arrow", "eks1", "au1", "escreve"),
    ("arrow", "eks1", "dd1", ""),
    ("arrow", "eks2", "au2", "escreve"),
    ("arrow", "eks2", "dd2", ""),
    ("arrow", "dd1", "dd2", "replicação global", dict(both=True, dy=-16)),
    ("arrow", "au1", "au2", "replicação bidirecional (escrita nas duas regiões)", dict(both=True, dy=-18, color="#b00020", tcolor="#b00020")),
    ("arrow", "s31", "s32", "CRR", dict(both=True)),
])

os.makedirs(OUT, exist_ok=True)
for name, spec in SPECS.items():
    with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
        f.write(render(spec))
    print(name, spec["size"][0], spec["size"][1])
