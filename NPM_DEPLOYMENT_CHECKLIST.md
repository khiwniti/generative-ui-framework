# NPM Package Deployment Checklist

## Pre-Deployment Status

### Packages Ready for Publishing

| Package | Version | Build Status | Location |
|---------|---------|--------------|----------|
| `@generative-ui/client` | 0.1.0 | Ready | `packages/client/dist/` |
| `@ag-ui/client` | 0.1.0 | Ready | `packages/ag-ui-client/dist/` |
| `@ag-ui/proto` | 0.1.0 | Ready | `packages/ag-ui-proto/dist/` |

### Package Contents Verification

#### @generative-ui/client
- [x] `dist/index.js` (ES Module) - 58.73 kB
- [x] `dist/index.cjs` (CommonJS) - 40.02 kB
- [x] `dist/index.d.ts` (TypeScript definitions)
- [x] Source maps included
- [x] README.md
- [x] LICENSE (MIT)
- [x] `.npmrc` (public access)
- [x] `.npmignore` configured

#### @ag-ui/client
- [x] `dist/index.js` (ES Module)
- [x] `dist/index.d.ts` (TypeScript definitions)
- [x] Source maps included
- [x] README.md
- [x] LICENSE (MIT)
- [x] `.npmrc` (public access)
- [x] `.npmignore` configured

#### @ag-ui/proto
- [x] `dist/index.js` (ES Module)
- [x] `dist/index.d.ts` (TypeScript definitions)
- [x] Source maps included
- [x] README.md
- [x] LICENSE (MIT)
- [x] `.npmrc` (public access)
- [x] `.npmignore` configured

## Pre-Publish Checklist

### 1. NPM Authentication (REQUIRED)
```bash
# Check if logged in
npm whoami

# If not logged in, authenticate:
npm login
# or for automation:
npm adduser
```

**Status:** Not authenticated - Run `npm login` before publishing

### 2. Version Verification
```bash
# Check current versions
npm run build
npm run test  # If tests exist
```

**Status:** All packages at v0.1.0 - Ready for initial publish

### 3. Dry Run (Recommended)
```bash
# Test publish without actually publishing
npm publish -w @generative-ui/client --dry-run
npm publish -w @ag-ui/client --dry-run
npm publish -w @ag-ui/proto --dry-run
```

## Publishing Commands

### Individual Package Publishing

```bash
# Publish @generative-ui/client
npm run client:publish

# Publish @ag-ui/client
npm run ag-ui-client:publish

# Publish @ag-ui/proto
npm run ag-ui-proto:publish
```

### Publish All Packages

```bash
# Publish all packages in sequence
npm run publish:all
```

### Manual Publishing (if needed)

```bash
# Navigate to package and publish
cd packages/client && npm publish --access public
cd packages/ag-ui-client && npm publish --access public
cd packages/ag-ui-proto && npm publish --access public
```

## Post-Publishing Verification

### 1. Verify Package is Live
```bash
# Check if package is published
npm view @generative-ui/client
npm view @ag-ui/client
npm view @ag-ui/proto
```

### 2. Test Installation
```bash
# Test in a clean directory
mkdir test-install && cd test-install
npm init -y
npm install @generative-ui/client @ag-ui/client @ag-ui/proto
```

### 3. Verify Package Contents
```bash
# List package contents
npm pack --dry-run
```

## NPM Registry URLs

After publishing, packages will be available at:

- https://www.npmjs.com/package/@generative-ui/client
- https://www.npmjs.com/package/@ag-ui/client
- https://www.npmjs.com/package/@ag-ui/proto

## Troubleshooting

### Common Issues

1. **ENEEDAUTH**: Not logged in to npm
   - Solution: Run `npm login`

2. **EPUBLISHCONFLICT**: Version already exists
   - Solution: Bump version in package.json

3. **E403**: Forbidden (package name taken or scope access)
   - Solution: Ensure you have access to the scope

4. **E404**: Package not found (during view)
   - Solution: Package may not be published yet, wait a few minutes

### Scope Access Requirements

For `@generative-ui` and `@ag-ui` scopes, you need:
- NPM account with verified email
- Access to the organization/scope on npm
- `access=public` in `.npmrc` (already configured)

## Version Management

### Bumping Versions

```bash
# Patch version (0.1.0 -> 0.1.1)
npm version patch -w @generative-ui/client

# Minor version (0.1.0 -> 0.2.0)
npm version minor -w @generative-ui/client

# Major version (0.1.0 -> 1.0.0)
npm version major -w @generative-ui/client
```

### Publishing Specific Versions

```bash
# Publish with specific tag
npm publish -w @generative-ui/client --tag beta
npm publish -w @generative-ui/client --tag next
```

## CI/CD Publishing (GitHub Actions)

Example workflow for automated publishing:

```yaml
name: Publish to NPM
on:
  push:
    branches: [main]
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
          registry-url: 'https://registry.npmjs.org'
      - run: npm ci
      - run: npm run build
      - run: npm run test
      - run: npm run publish:all
        env:
          NODE_AUTH_TOKEN: ${{ secrets.NPM_TOKEN }}
```

## Next Steps

1. [ ] Authenticate with NPM (`npm login`)
2. [ ] Run dry-run publish to verify
3. [ ] Publish packages using `npm run publish:all`
4. [ ] Verify packages on npmjs.com
5. [ ] Test installation in a fresh project
6. [ ] Update documentation with installation instructions
