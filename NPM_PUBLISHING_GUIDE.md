# npm Publishing Guide - Generative UI Framework

Complete guide for publishing @generative-ui/client to npm registry.

## 📋 Prerequisites

### 1. npm Account Setup

```bash
# Create account at https://www.npmjs.com/signup
# Or login if you have an account
npm login

# Verify login
npm whoami
# Should output your npm username
```

### 2. Organization Setup (Optional but Recommended)

For scoped packages like `@generative-ui/client`:

```bash
# Create organization at: https://www.npmjs.com/org/create
# Organization name: generative-ui

# Or use your personal scope
# Package will be: @your-username/client
```

### 3. Environment Check

```bash
# Check Node.js version (should be >=18.0.0)
node --version

# Check npm version (should be >=9.0.0)
npm --version

# Install dependencies
cd packages/client
npm install
```

---

## 🚀 Publishing Steps

### Step 1: Pre-Publish Checklist

**✅ Complete these before publishing:**

```bash
cd packages/client

# 1. Update version in package.json
# Follow semantic versioning: MAJOR.MINOR.PATCH
# - MAJOR: Breaking changes
# - MINOR: New features (backward compatible)
# - PATCH: Bug fixes

# 2. Update CHANGELOG.md
# Document all changes in this release

# 3. Run tests
npm test

# 4. Run linter
npm run lint

# 5. Type check
npm run typecheck

# 6. Build package
npm run build

# 7. Verify build outputs
ls -la dist/
# Should see: index.js, index.cjs, index.d.ts, and other files
```

### Step 2: Package Validation

```bash
# Check package contents (dry run)
npm pack --dry-run

# Creates a tarball preview showing exactly what will be published
# Review the output carefully!

# Verify package.json fields
npm pkg get name version main types exports

# Check for issues
npm publish --dry-run
```

### Step 3: Version Bump

```bash
# Option A: Manual version update
# Edit package.json and CHANGELOG.md manually

# Option B: Use npm version (recommended)
npm version patch   # 0.1.0 -> 0.1.1 (bug fixes)
npm version minor   # 0.1.0 -> 0.2.0 (new features)
npm version major   # 0.1.0 -> 1.0.0 (breaking changes)

# This automatically:
# - Updates package.json version
# - Creates a git commit
# - Creates a git tag
```

### Step 4: Publish to npm

```bash
# For first-time publish (scoped package)
npm publish --access public

# For subsequent publishes
npm publish

# For pre-release versions (e.g., 0.1.0-beta.1)
npm publish --tag beta

# For testing with test npm registry
npm publish --registry http://localhost:4873
```

### Step 5: Verify Publication

```bash
# Check on npm website
open https://www.npmjs.com/package/@generative-ui/client

# Or install in a test project
mkdir test-install
cd test-install
npm init -y
npm install @generative-ui/client

# Test import
node -e "console.log(require('@generative-ui/client'))"
```

### Step 6: Post-Publish

```bash
# Push git tags
git push --tags

# Push commits
git push origin main

# Create GitHub release
# Go to: https://github.com/user/generative-ui-framework/releases/new
# Tag: v0.1.0
# Title: Release v0.1.0
# Description: Copy from CHANGELOG.md
```

---

## 📦 Package Structure Verification

### Files Included in Package

Based on `package.json` "files" field:

```
@generative-ui/client/
├── dist/                 # Build outputs (✅ INCLUDED)
│   ├── index.js         # ESM bundle
│   ├── index.cjs        # CommonJS bundle
│   ├── index.d.ts       # Type definitions
│   └── ...
├── README.md            # Documentation (✅ INCLUDED)
├── LICENSE              # MIT license (✅ INCLUDED)
├── CHANGELOG.md         # Version history (✅ INCLUDED)
└── package.json         # Package metadata (✅ ALWAYS INCLUDED)
```

### Files Excluded (.npmignore)

```
❌ src/                  # Source code (not needed)
❌ tests/                # Test files
❌ *.config.ts           # Config files
❌ node_modules/         # Dependencies
❌ .env                  # Environment variables
```

**Verify:**
```bash
npm pack
tar -xzf generative-ui-client-0.1.0.tgz
tree package/
# Should match the included structure above
```

---

## 🔑 Important package.json Fields

### Critical Fields for npm

```json
{
  "name": "@generative-ui/client",          // ✅ Required: Scoped package name
  "version": "0.1.0",                        // ✅ Required: Semantic version
  "description": "React SDK for...",         // ✅ Required: Short description
  "main": "dist/index.js",                   // ✅ Required: Entry point
  "types": "dist/index.d.ts",                // ✅ Required: TypeScript definitions
  "license": "MIT",                          // ✅ Required: License type
  
  "exports": {                               // ✅ Recommended: Modern module resolution
    ".": {
      "import": "./dist/index.js",          // ESM
      "require": "./dist/index.cjs",        // CommonJS
      "types": "./dist/index.d.ts"          // TypeScript
    }
  },
  
  "files": ["dist", "README.md", "LICENSE"], // ✅ Recommended: Whitelist
  
  "keywords": [                              // ✅ Recommended: Searchability
    "react", "ui", "generative", "ai"
  ],
  
  "repository": {                            // ✅ Recommended: Source link
    "type": "git",
    "url": "git+https://github.com/..."
  },
  
  "bugs": {                                  // ✅ Recommended: Issue tracker
    "url": "https://github.com/.../issues"
  },
  
  "homepage": "https://github.com/...",      // ✅ Recommended: Documentation
  
  "engines": {                               // ✅ Recommended: Version requirements
    "node": ">=18.0.0",
    "npm": ">=9.0.0"
  },
  
  "peerDependencies": {                      // ✅ Required: React peer deps
    "react": "^18.0.0",
    "react-dom": "^18.0.0"
  }
}
```

---

## 🔒 Security Best Practices

### 1. Enable 2FA on npm

```bash
# Enable 2FA for login and publishing
npm profile enable-2fa auth-and-writes

# Verify 2FA status
npm profile get
```

### 2. Use npm Tokens (CI/CD)

```bash
# Create automation token for CI/CD
npm token create --read-only    # For npm install
npm token create --cidr=0.0.0.0/0  # For npm publish (restrict IP if possible)

# List tokens
npm token list

# Revoke token
npm token revoke <token_id>
```

### 3. Audit Dependencies

```bash
# Check for vulnerabilities
npm audit

# Fix automatically (if possible)
npm audit fix

# Review manual fixes
npm audit fix --force
```

### 4. Sign Packages (Optional)

```bash
# Install pgp
npm install -g pgp

# Sign package
npm publish --otp=123456  # One-Time Password from 2FA
```

---

## 🎯 Version Strategy

### Semantic Versioning (SemVer)

**Format:** `MAJOR.MINOR.PATCH` (e.g., 1.2.3)

**Rules:**
- **MAJOR** (1.0.0 → 2.0.0): Breaking changes
  - API removed or changed incompatibly
  - User code requires updates
  
- **MINOR** (1.0.0 → 1.1.0): New features (backward compatible)
  - New API added
  - Existing code still works
  
- **PATCH** (1.0.0 → 1.0.1): Bug fixes
  - No API changes
  - Fixes only

### Pre-Release Versions

```bash
# Alpha (early testing)
0.1.0-alpha.1, 0.1.0-alpha.2

# Beta (feature complete, testing)
0.1.0-beta.1, 0.1.0-beta.2

# Release candidate (final testing)
0.1.0-rc.1, 0.1.0-rc.2

# Publish pre-release
npm publish --tag beta
npm publish --tag alpha
npm publish --tag rc

# Users install with tag
npm install @generative-ui/client@beta
```

### Version 0.x.x (Initial Development)

- **0.1.0**: First release (current)
- **0.2.0**: Minor features/breaking changes allowed
- **1.0.0**: Production-ready stable API

---

## 📊 Post-Publish Monitoring

### 1. Check npm Stats

```bash
# View package page
open https://www.npmjs.com/package/@generative-ui/client

# Check download stats (after 24h)
npm info @generative-ui/client

# View on npm trends
open https://npmtrends.com/@generative-ui/client
```

### 2. Monitor Issues

- Watch GitHub issues
- Monitor npm deprecation warnings
- Check security advisories

### 3. Unpublish (Emergency Only)

```bash
# ⚠️ Only within 72 hours of publish
npm unpublish @generative-ui/client@0.1.0

# ⚠️ Unpublish entire package (rarely needed)
npm unpublish @generative-ui/client --force

# Better: Deprecate instead
npm deprecate @generative-ui/client@0.1.0 "Use version 0.1.1 instead"
```

---

## 🚨 Common Issues & Solutions

### Issue 1: "Cannot publish over existing version"

**Solution:**
```bash
# Bump version
npm version patch

# Or manually update package.json
```

### Issue 2: "403 Forbidden - you must verify your email"

**Solution:**
```bash
# Check email and click verification link
npm profile get

# Resend verification
# Visit: https://www.npmjs.com/settings/profile
```

### Issue 3: "402 Payment Required - you must sign up for private packages"

**Solution:**
```bash
# Scoped packages are private by default
# Publish with public access
npm publish --access public
```

### Issue 4: "Package name too similar to existing package"

**Solution:**
```bash
# Change package name in package.json
# Or use scoped package: @your-username/package-name
```

### Issue 5: "Missing or invalid fields in package.json"

**Solution:**
```bash
# Validate package.json
npm pkg fix

# Check required fields
npm pkg get name version description license main
```

---

## 📚 Automation (CI/CD)

### GitHub Actions Workflow

Create `.github/workflows/publish.yml`:

```yaml
name: Publish to npm

on:
  release:
    types: [created]

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
          registry-url: 'https://registry.npmjs.org'
      
      - name: Install dependencies
        run: |
          cd packages/client
          npm ci
      
      - name: Run tests
        run: |
          cd packages/client
          npm test
      
      - name: Build
        run: |
          cd packages/client
          npm run build
      
      - name: Publish to npm
        run: |
          cd packages/client
          npm publish --access public
        env:
          NODE_AUTH_TOKEN: ${{ secrets.NPM_TOKEN }}
```

**Setup:**
1. Create npm automation token
2. Add to GitHub Secrets as `NPM_TOKEN`
3. Create release → auto-publish

---

## ✅ Final Checklist

Before publishing v0.1.0:

- [ ] All tests passing (`npm test`)
- [ ] No linting errors (`npm run lint`)
- [ ] TypeScript compiles (`npm run typecheck`)
- [ ] Build successful (`npm run build`)
- [ ] README.md complete with examples
- [ ] LICENSE file present (MIT)
- [ ] CHANGELOG.md updated with v0.1.0 changes
- [ ] package.json version updated to 0.1.0
- [ ] .npmignore configured correctly
- [ ] .npmrc configured for public access
- [ ] npm account verified and logged in
- [ ] 2FA enabled on npm account
- [ ] Dry run successful (`npm publish --dry-run`)
- [ ] Git committed and tagged
- [ ] GitHub repository public (if OSS)
- [ ] Dependencies audited (`npm audit`)
- [ ] Package tested in fresh project

---

## 🎉 Publish Command (Final)

```bash
cd packages/client

# Final verification
npm test && npm run build && npm publish --dry-run

# 🚀 Publish!
npm publish --access public

# Verify
npm view @generative-ui/client

# Success! 🎊
```

---

## 📞 Support

**Issues?**
- npm support: https://npmjs.com/support
- GitHub issues: https://github.com/user/generative-ui-framework/issues

**Resources:**
- npm docs: https://docs.npmjs.com
- Publishing guide: https://docs.npmjs.com/packages-and-modules/contributing-packages-to-the-registry
- SemVer: https://semver.org

---

**Happy Publishing! 🚀**
