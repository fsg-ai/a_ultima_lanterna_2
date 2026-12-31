# A Última Lanterna

Animação de 10 s (240 frames, 24 fps) feita em Blender via Python. O **GitHub Actions**
renderiza e o **GitHub Pages** publica (o Pages sozinho só serve arquivos estáticos).

## Publicar

1. Crie um repositório **vazio e público** no GitHub (sem README).
2. Em **Settings → Pages → Build and deployment → Source**, escolha **GitHub Actions**.
3. Nesta pasta:

       git remote add origin https://github.com/SEU_USUARIO/SEU_REPO.git
       git push -u origin main

4. Acompanhe na aba **Actions**. No fim, o site fica em `https://SEU_USUARIO.github.io/SEU_REPO/`.

Se o push for feito antes do passo 2, a publicação falha: ative o Pages e use **Re-run failed jobs**.

## Qualidade

Actions → *Renderizar e publicar* → **Run workflow**.

| Opção | Resolução | Samples |
|---|---|---|
| previa | 640×360 | 16 |
| padrao (usada no push) | 1280×720 | 32 |
| alta | 1920×1080 | 96 |

## Como funciona

20 jobs renderizam 12 frames cada; um job junta os PNGs com ffmpeg em
`public/video/ultima_lanterna.mp4`; o último publica a pasta `public/`.
O MP4 não é commitado no git (evita inchar o repositório): ele existe no site publicado.

Repositório privado consome os minutos da sua conta (e o Pages em repositório privado exige plano pago).

## Rodar no seu computador (Python 3.11 e ffmpeg)

    pip install -r requirements.txt
    python scripts/render.py --qualidade previa
    bash scripts/montar_video.sh

## Créditos

Modelo *Lantern*: Khronos glTF Sample Assets, CC0 1.0.
