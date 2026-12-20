# StudyFlow Design System (Part 02)

An **Editorial Academic Dashboard** with restrained **Neo-Brutalist** influences.

## Design Tokens

All global visual values are defined in `frontend/assets/css/tokens.css`:

| Token | Value | Usage |
| --- | --- | --- |
| `--color-bg-page` | `#F5F2E9` | Primary warm cream page background |
| `--color-bg-sidebar` | `#183529` | Deep forest-green sidebar |
| `--color-accent` | `#D6F45B` | Lime-green active highlight & primary buttons |
| `--color-text-primary` | `#252A25` | Headings and body text |
| `--color-text-secondary` | `#77796F` | Metadata and secondary labels |
| `--color-border` | `#DCD9CD` | Thin neutral hairline borders |
| `--color-bg-card` | `#FFFFFF` | Card and top-bar surfaces |

## Typography

- **Headings:** `Manrope` (`--font-heading`)
- **Body:** `Inter` (`--font-body`)
- **Technical labels, timestamps, code:** `JetBrains Mono` (`--font-mono`)

## Stylesheet Architecture

Load stylesheets in this order:
1. `assets/css/tokens.css`
2. `assets/css/base.css`
3. `assets/css/layout.css`
4. `assets/css/components.css`

Load interactive controllers:
- `assets/js/components.js` (exposes `window.StudyFlowUI.openModal`, `closeModal`, and `toast`).

## Included Components (18)

1. Sidebar (`.sf-sidebar`, `.sf-nav-item`, `.is-active`)
2. Top navigation (`.sf-topbar`, `.sf-breadcrumb`)
3. Primary button (`.sf-btn.sf-btn--primary`)
4. Secondary button (`.sf-btn.sf-btn--secondary`)
5. Icon button (`.sf-icon-btn`)
6. Search input (`.sf-search`, `.sf-search__input`)
7. Dropdown (`.sf-dropdown`, `data-sf-dropdown`)
8. Modal (`.sf-modal-backdrop`, `.sf-modal`)
9. Video card (`.sf-video-card`)
10. Chapter card (`.sf-chapter-card`)
11. Progress bar (`.sf-progress`, `.sf-progress--accent`)
12. Statistics card (`.sf-stat-card`, `.sf-stat-card--accent`)
13. Tabs (`.sf-tabs`, `data-sf-tabs`)
14. Tooltip (`.sf-tooltip`, `.sf-tooltip__content`)
15. Toast notification (`StudyFlowUI.toast(...)`)
16. Loading skeleton (`.sf-skeleton`)
17. Empty state (`.sf-empty-state`)
18. Confirmation dialog (`.sf-modal--compact`, `role="alertdialog"`)

## Viewing the Showcase

Serve `frontend/` locally:

```powershell
cd "d:\Study Flow\frontend"
..\backend\.venv\Scripts\python.exe -m http.server 5500
```

- Dashboard shell: `http://127.0.0.1:5500/`
- Complete design system gallery: `http://127.0.0.1:5500/pages/design-system.html`
