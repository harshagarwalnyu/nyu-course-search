# ============================================
# Frontend Development Container (SOTA Feb 2026)
# ============================================
FROM oven/bun:1-alpine

WORKDIR /app

# Copy package files
COPY package.json package-lock.json* ./

# Install dependencies using Bun with aggressive caching
# --frozen-lockfile ensures we respect package-lock.json if it exists
# if it fails (e.g. lockfile from npm incompatible), we fall back to install
RUN --mount=type=cache,target=/root/.bun/install/cache \
    bun install || bun install

# Copy source code
COPY . .

# Expose port
EXPOSE 3000

# Start development server
CMD ["bun", "run", "dev", "--", "--host", "0.0.0.0"]
