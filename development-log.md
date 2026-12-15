## Milestone 1 – Initial setup (2026-12-14)

- **Work completed:** Set up the project structure, virtual environment, dependencies, README and a /health endpoint.
- **Decision / problem:** The first push failed with a 403 error because my Mac was signed in to a different GitHub account. I fixed the credentials for the remote.
- **Commits:** https://github.com/lspss94219/piazza/commit/b0c0c92


## Milestone 2 – Application development (2026-12-14)

- **Work completed:** Added data models, JWT authentication, post creation and browsing, reactions, comments, expiry checks and most-active ranking. Tested them manually through /docs.
- **Decision / problem:** Like counts and status are calculated on request instead of stored, to avoid inconsistent data. Validation errors do not repeat the input, so passwords are not exposed.
- **Commits:**
  - https://github.com/lspss94219/piazza/commit/d0575bc (data models)
  - https://github.com/lspss94219/piazza/commit/7a2c394 (authentication)
  - https://github.com/lspss94219/piazza/commit/95cc022 (posts)
  - https://github.com/lspss94219/piazza/commit/e1abbcd (interactions and ranking)


  ## Milestone 3 – Automated testing (2026-12-15)

- **Work completed:** Added 12 unit tests and 69 API tests covering TC01–TC20 and the extra cases, plus a test matrix and saved output. All 81 passed.
- **Decision / problem:** Each test uses its own temporary database and a controllable clock, so tests do not depend on order or waiting.
- **Commits:** https://github.com/lspss94219/piazza/commit/cc5e98308053e2d3f40e9f8f917c8309fcb7a2f8