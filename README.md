# website-preview

Previews of [r-jupyter's website](https://github.com/r-jupyter/r-jupyter.github.io),
to read articles as they will look while we write them:
<https://r-jupyter.github.io/website-preview/>.

Each open pull request of the website, drafts included, has its own at
`https://r-jupyter.github.io/website-preview/pr-<number>/`. Pages say that they
are drafts, and ask search engines not to list them. When a pull request is merged
or closed, its preview goes away.

## When it updates

The `preview` workflow looks for changes every 15 minutes, though GitHub may start
it later than that. To not wait, use *Run workflow* in the
[Actions tab](https://github.com/r-jupyter/website-preview/actions/workflows/preview.yaml),
or:

```bash
gh workflow run preview.yaml -R r-jupyter/website-preview
```

GitHub turns off scheduled workflows after 60 days without a commit in this
repository: enable it again in the Actions tab.

## Good to know

- Previews are public. Pull requests from forks don't get one: push the branch to
  the website's repository.
- The website is made for the root of its address. `build.py` changes the links that
  start with `/`, so that they stay in the preview.
- A pull request that doesn't build is listed without a preview, and the others are
  still published.

## Build it

With Python and [Quarto](https://quarto.org), `python3 build.py build` builds the
previews into `_site/`. Their links work at `/website-preview/`:

```bash
mkdir -p _work/site && cp -R _site _work/site/website-preview
python3 -m http.server --directory _work/site
```

Then open <http://localhost:8000/website-preview/>.
