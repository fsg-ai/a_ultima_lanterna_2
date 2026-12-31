"""Renderiza um intervalo de frames em PNG.  Ex.: python scripts/render.py --inicio 1 --fim 12"""
import argparse
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

import bpy
import ultima_lanterna as cena_lanterna

QUALIDADES = {                 # (largura, altura), samples
    "previa": ((640, 360), 16),
    "padrao": ((1280, 720), 32),
    "alta": ((1920, 1080), 96),
}

p = argparse.ArgumentParser()
p.add_argument("--qualidade", choices=QUALIDADES, default="padrao")
p.add_argument("--inicio", type=int, default=1)
p.add_argument("--fim", type=int, default=cena_lanterna.FRAMES)
p.add_argument("--saida", default=os.path.join(RAIZ, "frames"))
args = p.parse_args()

cena_lanterna.RES, cena_lanterna.SAMPLES = QUALIDADES[args.qualidade]
cena_lanterna.main()

cena = bpy.context.scene
img = cena.render.image_settings
if hasattr(img, "media_type"):          # Blender 5.x
    img.media_type = "IMAGE"
img.file_format = "PNG"
cena.frame_start, cena.frame_end = args.inicio, args.fim
cena.render.filepath = os.path.join(os.path.abspath(args.saida), "frame_")
bpy.ops.render.render(animation=True)
