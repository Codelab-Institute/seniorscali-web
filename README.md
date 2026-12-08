# seniorscali.co — static copy

A static copy (HTML, CSS, JS and images) of https://seniorscali.co, which ran on an ASP.NET CMS hosted by lncproducciones. Every page keeps its live URL path, so existing Google search results still lead to the right page.

## Layout

| Live URL | File |
|---|---|
| `/` | `index.html` (redirects to `/site/inicio`, like the live site) |
| `/site/inicio`, `/site/nosotros`, `/site/servicios`, `/site/pmf`, `/site/blog`, `/site/contacto` | `site/<page>/index.html` |
| `/site/ver/<id>/<slug>` (the 4 blog posts) | `site/ver/<id>/<slug>/index.html` |

- `assets/`, `css/`, `img/`, `favicon.ico`: the live site's own files, at their original paths.
- `img/remote/`: blog images that were hosted on the CMS server (`contents.lncproducciones.com`).
- `assets/js/contact-form.js`: **written by hand, not downloaded.** It powers the contact form (see below).
- `scripts/mirror.py`: the script that generated this copy.
- `.nojekyll`: tells GitHub Pages to serve the files as they are, without a Jekyll build.

## Differences from the live site

- **Contact form.** The original posted to the ASP.NET server. It now has two buttons: **ENVIAR POR WHATSAPP** opens WhatsApp to +57 313 544 9717, and **ENVIAR POR CORREO** opens an email to seniorscali@gmail.com. Both arrive with the form's contents already filled in.
- **Matomo analytics removed.** It was a visitor-statistics tracker that reported to the CMS company's server.
- **Dead template link removed:** a `<link rel="manifest">` that pointed to `html.designingmedia.com`.
- **CDN links** (jQuery, AOS, Font Awesome, Magnific Popup) still load from public CDNs. They changed from `//` to `https://` so local previews work.

Everything else (text, layout, styles, the YouTube embed, social and WhatsApp links) is unchanged.

## Preview locally

```sh
python3 -m http.server 8000
```

Then open http://127.0.0.1:8000/.

## Deploy

Every internal link is relative (`../../img/logo-web.png`, `../nosotros/`), so the site works both at a domain root (`seniorscali.co`) and under a sub-path (`codelab-institute.github.io/seniorscali-web/`).

- **GitHub Pages:** live at https://codelab-institute.github.io/seniorscali-web/ (Settings → Pages: "Deploy from a branch", `main`, `/ (root)`). To serve it as `seniorscali.co`, set the custom domain there, then point the DNS at GitHub Pages:
  - A records for `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
  - CNAME for `www` → `codelab-institute.github.io`

  Changing the DNS is the cutover: visitors stop reaching the old CMS site.
- **Netlify:** publish directory `.`, no build command. Add `seniorscali.co` as the custom domain.

Both hosts answer `/site/nosotros` with a 301 redirect to `/site/nosotros/`. Google follows that redirect and moves the page to the new URL.

## Re-running the mirror

This only works while the old site is still online.

```sh
python3 -I scripts/mirror.py          # writes into this folder
python3 -I scripts/mirror.py /tmp/out # or into another folder
```

- It only uses Python's standard library.
- It crawls from `/site/inicio` and follows internal links. It downloads every same-site asset, plus any CSS references (fonts, backgrounds) and the CMS-hosted images.
- It strips Matomo, replaces the contact form and writes every internal link as a relative path.
- It then checks that every internal link is relative, stays inside the site and resolves. It exits with status 1 if a link fails that check, unless the link is also broken on the live site.
- The live server drops connections often, so the script pauses between requests and retries. A full run takes several minutes.
- **It overwrites the pages**, so any hand edits to `site/**/index.html` are lost. Once the site is maintained by hand, stop using the script.

## Known gaps

- **Unlinked CMS pages aren't copied.** Only pages the site links to were copied. The CMS also answered other `/site/ver/<id>` URLs: content blocks for services, staff and testimonials, plus pages belonging to other CMS clients. If Google indexed any of these, those URLs will now 404. To find them, check the "Pages" report in Google Search Console.
- **One image is broken on the live site too.** The contacto page links `assets/images/carousel-bottom-img.png` with a relative path, which resolves to `/site/assets/...` and returns 404 on the live site. It was left as is.
- **Leftover link.** The footer's "Powered by" link points to the CMS company (`concd.me/psweb`).
