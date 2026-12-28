# Changelog

## [0.3.0](https://github.com/smorinlabs/repo-ffwd/compare/v0.2.0...v0.3.0) (2026-12-28)


### Features

* **cli:** add repeatable --exclude option to repo commands ([171b830](https://github.com/smorinlabs/repo-ffwd/commit/171b830b67b0aa8362cd694826fc009d6f9adb9c))


### Bug Fixes

* **ci:** preserve pytest positional arguments ([ae95ff8](https://github.com/smorinlabs/repo-ffwd/commit/ae95ff849711095a4b4bd23d89d16441d7f6e8e2))
* **ci:** sync all extras in ci-local and check staged files ([496bfc2](https://github.com/smorinlabs/repo-ffwd/commit/496bfc27024242988f459037344d34c9b6911865))
* **discovery:** tighten cli --exclude semantics and windows tilde test ([ad36b1b](https://github.com/smorinlabs/repo-ffwd/commit/ad36b1b560bbfaa693c60e74cd34be90733b78af))
* **muse:** allow replay of retired contributor audit runs ([8287730](https://github.com/smorinlabs/repo-ffwd/commit/82877307b96c03e9c21676b88c9fe49965af5357))
* **muse:** guard non-string historic model in triage replay ([235af05](https://github.com/smorinlabs/repo-ffwd/commit/235af052c2b878fb1e07e387910e06cf51466a73))
* **tests:** decode just dump output as utf-8 on Windows ([5f73c4f](https://github.com/smorinlabs/repo-ffwd/commit/5f73c4ff86ebc10f7eb4d90da93a84c1d4171aff))


### Dependencies

* **deps:** update astral tooling to uv 0.13.12, ruff 0.17.6, and ty 1.0.0 ([af81807](https://github.com/smorinlabs/repo-ffwd/commit/af81807583a816654c2362c69fa78a214bfbb6f5))

## [0.2.0](https://github.com/smorinlabs/repo-ffwd/compare/v0.1.0...v0.2.0) (2026-11-26)


### ⚠ BREAKING CHANGES

* rename package, CLI, and bundled skill to repo-ffwd

### Features

* **cli:** add noun-verb repo commands, guided config setup, doctor, and conformance tests ([c89c603](https://github.com/smorinlabs/repo-ffwd/commit/c89c60386ea885b03119fa7311922a51d0f7c0bd))
* **core:** add parallel repo discovery, git adapter, and sync engine ([12c0c2c](https://github.com/smorinlabs/repo-ffwd/commit/12c0c2c8948356851c3b6091fa2b683bafe8e0c8))
* rename package, CLI, and bundled skill to repo-ffwd ([7b6ee63](https://github.com/smorinlabs/repo-ffwd/commit/7b6ee630c9ff9e367af2884191b0e6ab08925642))
* **skill:** add bundled public repo-updater skill, plugin manifests, readme, and hygiene gate ([3de6b18](https://github.com/smorinlabs/repo-ffwd/commit/3de6b18694455616a0148ae70ffbdc005a889d7d))
* **status:** add sync states, filtering, detailed view, and legend ([7aa6341](https://github.com/smorinlabs/repo-ffwd/commit/7aa63418ae662981e1497b0120bda41d2a68ff08))


### Dependencies

* **deps-dev:** bump cogapp ([d38d132](https://github.com/smorinlabs/repo-ffwd/commit/d38d1324eb58310ae0441186dbd5637434121f41))
* **deps-dev:** bump the lint-and-format group across 1 directory with 2 updates ([f29698c](https://github.com/smorinlabs/repo-ffwd/commit/f29698c9be32a03418ad65fdac087df9dc9c8ea3))
* **deps-dev:** bump the test group across 1 directory with 3 updates ([ae5d711](https://github.com/smorinlabs/repo-ffwd/commit/ae5d711b62e1f84f1ca1804c3ff141c1141a5f46))
* **deps:** bump fastapi-pagination from 0.16.0 to 0.16.3 ([a621027](https://github.com/smorinlabs/repo-ffwd/commit/a621027f2b9df9844d82631d6debae4028016911))
* **deps:** bump pydantic ([69b0726](https://github.com/smorinlabs/repo-ffwd/commit/69b0726d5579476e21a056187ccaa08d5b800a70))
* **deps:** bump the github-actions group across 1 directory with 2 updates ([0020f60](https://github.com/smorinlabs/repo-ffwd/commit/0020f60573abb2bbfaec5ca05af89063480bf4da))

## Changelog
