# SignalSurge B.V. website refresh

Static multi-page website prepared for GitHub push and Netlify deployment.

## Included
- Home page with stronger offshore, oil & gas and engineering positioning
- Services page
- Sectors page
- Projects page
- 3D Engineering page with Fabriverse link
- About page
- Contact page with Netlify-ready form
- New SignalSurge SVG logo + favicon + social preview image
- Shared CSS and JS assets

## Notes
- The scrolling client banner uses clean text-based wordmark badges. If you later collect approved client logo files, replace the items in `index.html` with `<img>` tags.
- `og-image.svg` is included for social previews.

## Push to GitHub
```bash
git init
git add .
git commit -m "SignalSurge site refresh"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPO.git
git push -u origin main
```

## Connect Netlify to GitHub
1. Open your Netlify site dashboard.
2. Go to **Site configuration** or **Build & deploy**.
3. Connect the site to your GitHub repository.
4. Build command: leave blank.
5. Publish directory: `/`

## Netlify Forms
The contact page already includes a basic Netlify form.
