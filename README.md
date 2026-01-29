# GitHub Skills Analyzer for Topcoder

TypeScript CLI tool that analyzes GitHub profiles and recommends matching Topcoder skills.

## Features
- GitHub repository analysis
- Language detection and statistics
- Topcoder Skills API integration
- Confidence scoring (0-100)
- Evidence-based recommendations
- Type-safe TypeScript implementation
- Production-ready error handling

## Tech Stack
- TypeScript 5.x (strict mode)
- @octokit/rest - GitHub API client
- axios - HTTP client
- commander - CLI framework
- chalk - Terminal colors
- dotenv - Environment variables

## Installation
npm install
npm run build

## Configuration
1. Copy environment template: cp .env.example .env
2. Add your GitHub token to .env: GITHUB_TOKEN=ghp_your_token_here
3. Get token from: https://github.com/settings/tokens (Required scopes: repo, user)

## Usage
npm start analyze

## Architecture
src/
  types/ - TypeScript interfaces
  config/ - Configuration with validation
  clients/ - API clients (GitHub, Topcoder)
  analyzers/ - Business logic
  utils/ - Utilities (logger)
  index.ts - CLI entry point

## Security
- No hardcoded secrets
- Environment variables only
- Input validation
- Typed error handling
- SAST compliant
- 0 vulnerabilities (npm audit)

## Development
npm run dev - Run in dev mode
npm run lint - Lint code
npm run lint:fix - Fix lint issues
npm run audit - Security audit

## Quality Metrics
- TypeScript: Strict mode
- ESLint: 0 errors, 0 warnings
- NPM Audit: 0 vulnerabilities
- SAST: Production-ready

## License
ISC
