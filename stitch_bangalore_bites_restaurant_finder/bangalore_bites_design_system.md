---
name: "Bangalore Bites — Pastel Food Discovery"
description: "Airy, calm, pastel-themed design system for Bangalore Bites, an AI-powered restaurant recommendation app."
---

## Overview

Bangalore Bites is an AI-powered restaurant discovery app for Bangalore that replaces dense, noisy food-delivery dashboards with a calm, editorial, pastel-toned experience. The aesthetic pairs soft blush-cream canvases, mint-tinted informational surfaces, and pastel coral calls to action with generous whitespace, pill-shaped filter chips, and gentle ambient shadows. No dark mode, no neon, and no purple-heavy gradients.

## Colors

The palette is built around warm, airy pastels anchored by high-contrast warm charcoal typography (`#3D3A3A`) so every surface remains crisp and readable.

- **Background (`blush-cream`):** `#FFF7F5` with a subtle mint-to-blush atmospheric wash in the hero.
- **Primary (`pastel-coral`):** `#F7A8A0` for primary CTAs, active slider tracks, and focus rings, paired with warm charcoal text (`#3D3A3A`).
- **Secondary (`soft-mint`):** `#B8E0D2` (and `#EBF7F2` / `#F3FFF9` mint tints) for AI summary cards, info banners, and secondary highlights.
- **Accent (`pale-peach`):** `#FFD6BA` for rank badges and warm micro-accents.
- **Surface (`warm-white`):** `#FFFAF8` for elevated cards over `#FFF7F5`, separated by `1px` rose-gray borders (`#EDE4E1`).
- **Status:** Soft sage (`#A8D5BA`) for ratings and success states; soft apricot (`#F5C6AA`) for gentle warnings and fallback notices (never harsh red).

```yaml
colors:
  blush-cream: "#FFF7F5"
  pastel-coral: "#F7A8A0"
  soft-mint: "#B8E0D2"
  pale-peach: "#FFD6BA"
  warm-white: "#FFFAF8"
  warm-charcoal: "#3D3A3A"
  muted-mauve: "#7A7373"
  rose-gray: "#EDE4E1"
  soft-sage: "#A8D5BA"
  soft-apricot: "#F5C6AA"
  mint-tint: "#EFF9F5"
  coral-tint: "#FFEDEA"
  peach-tint: "#FFEDE3"
  apricot-tint: "#FFEDE4"
  sage-tint: "#E8F5ED"
  primary: "#F7A8A0"
  on-primary: "#3D3A3A"
  primary-hover: "#F2968D"
  primary-container: "#FFEDEA"
  on-primary-container: "#53211D"
  secondary: "#B8E0D2"
  on-secondary: "#10372D"
  secondary-container: "#EFF9F5"
  on-secondary-container: "#294D43"
  tertiary: "#FFD6BA"
  on-tertiary: "#432B18"
  tertiary-container: "#FFEDE3"
  on-tertiary-container: "#5C412C"
  background: "#FFF7F5"
  on-background: "#3D3A3A"
  surface: "#FFFAF8"
  on-surface: "#3D3A3A"
  surface-container-low: "#FFF7F5"
  surface-container: "#FAF0ED"
  on-surface-variant: "#635D5D"
  outline: "#C7BCBA"
  outline-variant: "#EDE4E1"
  success: "#A8D5BA"
  on-success: "#0C3825"
  warning: "#F5C6AA"
  on-warning: "#462A16"
  error: "#F5C6AA"
  on-error: "#462A16"
```

## Typography

A dual-font pairing balances warmth and legibility: **Alegreya** (a warm humanist serif) is reserved strictly for the **Bangalore Bites** brand mark and hero title, while **Nunito** (a friendly, rounded sans-serif) handles all UI headings, form labels, filter chips, restaurant details, and body copy. **Spline Sans Mono** is available for any tabular or technical metadata.

```yaml
typography:
  display-lg:
    fontFamily: "Alegreya"
    fontSize: 44px
    fontWeight: 700
    lineHeight: 52px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Alegreya"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 40px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Nunito"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.2px
  title-lg:
    fontFamily: "Nunito"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 28px
    letterSpacing: 0px
  title-md:
    fontFamily: "Nunito"
    fontSize: 16px
    fontWeight: 700
    lineHeight: 24px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Nunito"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  body-md:
    fontFamily: "Nunito"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Nunito"
    fontSize: 15px
    fontWeight: 700
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Nunito"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Nunito"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
```

## Layout & Spacing

The layout uses a calm, centered single-column composition (`max-w-[720px]`) on desktop with generous outer breathing room, collapsing cleanly to a full-width stacked layout on mobile (`390px`) with `16px` horizontal padding and a sticky bottom CTA on the preference form. A strict `4px` / `8px` spacing grid keeps form controls, chips, and restaurant cards rhythmically aligned.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 40px
  page-margin: 24px
```

## Elevation & Depth

Depth is conveyed through subtle tonal separation (`#FFF7F5` canvas behind `#FFFAF8` cards), crisp `1px` rose-gray borders (`#EDE4E1`), and ultra-diffuse warm ambient shadows (`0 8px 24px -6px rgba(61, 58, 58, 0.06)`). Never use heavy drop shadows, dark overlays, or glassmorphic blur.

## Shapes

Generous, friendly rounding defines the silhouette: `16px`–`24px` corners on cards and form containers, `12px`–`16px` on inputs and buttons, and `9999px` full pills for locality chips, cuisine tags, segmented toggles, and rank badges. Background decoration uses subtle, low-opacity abstract plate rings and soft leaf SVG contours.

```yaml
rounded:
  sm: 8px
  DEFAULT: 12px
  md: 16px
  lg: 20px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are gentle and unhurried—`150ms` ease-out for chip toggles, segmented controls, and button hover states, and `300ms` cubic-bezier for loading spinner rotation and card reveal. All animations respect `prefers-reduced-motion`.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 300ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Warm, calm, helpful, and locally knowledgeable about Bangalore's neighborhoods (Indiranagar, Koramangala, Jayanagar, Malleswaram, Sadashivanagar, HSR Layout, Church Street).
- **Capitalisation:** Sentence case for headings, labels, buttons, and helper banners.
- **Action Labels:** Clear, outcome-oriented verbs ("Get recommendations", "Clear", "View on Zomato", "Adjust filters").
- **Empty & Error Copy:** Reassuring and constructive, never alarming ("Pick at least one locality (up to 5), then get recommendations.", "No restaurants matched. Try loosening filters.").
- **Numbers:** Tabular numerals for ratings (`★ 4.3`) and Indian Rupee formatting (`₹1,200 for two`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Banner** → `@components/banner.html` — `banner-info`, `banner-with-action`, `banner-dismissible`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Slider** → `@components/slider.html` — `slider-continuous`, `slider-discrete`, `slider-range`
- **Stepper** → `@components/stepper.html` — `stepper-standard`, `stepper-invalid`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
