<div align="center">
<img src="assets/LAM-E-GITHUB-SOCIAL-PREVIEW.png" alt="LAMRABTI-LANG — LAM-E" width="100%" />

# LAMRABTI-LANG
### LAM-E — Engineering ideas, expressed through language

[العربية](README_AR.md) · [Main page](README.md) · [Contact](docs/CONTACT.md) · [AI Master Prompt](docs/AI_MASTER_PROMPT.md) · [Brand guide](docs/BRAND-GUIDE.md)
</div>

## Overview

**LAM-E** is an experimental, Arabic-first domain-focused language and workspace for mathematical thinking and 2D engineering drafting. It is being developed as a practical environment for expressing dimensions, geometric elements and technical studies in a structured way.

The project combines a drawing editor with a separate calculation/evaluation environment. Keep those two workflows distinct when writing or generating `.lam` files.

## What the drawing environment covers

The known drawing command families include:

| Arabic command | Meaning |
|---|---|
| `خط` | Line |
| `جدار` | Wall |
| `مستطيل` | Rectangle |
| `دائرة` | Circle |
| `باب` | Door |
| `نافذة` | Window |
| `قياس` | Measurement / dimension |
| `اكتب` | Text annotation |
| `نقطة` | Point |

**Important:** This table identifies command names, not a complete grammar. Check the language reference and working examples shipped with the exact version you are using for argument order, separators, units and syntax. Do not assume that a valid command name alone makes a line executable.

## Current technical scope

- 2D drafting and dimension-oriented visualizations.
- Arabic command vocabulary in the drawing environment.
- A separate calculation/evaluation workflow.
- Termux-oriented development and launch workflow, where supported by the included setup files.

### What this project does not claim

- It is not a full 3D CAD kernel.
- It is not a certified structural, safety or construction verification tool.
- A 2D drawing or illustrative study is not proof of engineering compliance.
- An AI-generated `.lam` file is not considered valid until it is checked by the actual LAM-E parser/editor.

## Getting started

Use the setup script included in the project version you downloaded. In the Termux-enabled project layout, the documented workflow is:

```bash
bash setup-termux.sh
lam-studio
```

If those files or commands are not present in your copy, follow that version's setup notes rather than copying commands from a different release.

## Working with AI

Use the [AI Master Prompt](docs/AI_MASTER_PROMPT.md) as a starting instruction for ChatGPT or another coding assistant. Attach:

1. The language documentation for your exact version.
2. A small `.lam` file that already works.
3. The relevant examples or interpreter source, when available.

Then describe the requested object, dimensions, unit system, drawing scale, annotations and views. Require the AI to explain assumptions, generate the file, and validate it using the real LAM-E environment. The AI must not invent grammar, commands, automatic 3D capabilities or test results.

## Suggested experiment format

For each experiment, keep the following together:

- The source `.lam` file.
- A short purpose and assumptions note.
- Dimensions and units.
- A preview or exported drawing, if available.
- Validation notes: what was tested, what passed, and what remains approximate.

This makes the repository useful as a research log rather than a collection of unexplained files.

## Contributing

Bug reports and feature requests are welcome. Before opening an issue, check existing reports and include the version, exact input, expected result and actual result. Do not include API keys, passwords, personal data or private files.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [Contact](docs/CONTACT.md).

## Project identity

- Repository name: **LAMRABTI-LANG**
- Programming language name: **LAM-E**
- Maintainer profile: [@lamrabti-3](https://github.com/lamrabti-3)

These names are fixed identifiers. Features, syntax and internal architecture may evolve, but the project and language names remain unchanged.
