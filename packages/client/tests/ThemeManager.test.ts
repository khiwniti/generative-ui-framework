/**
 * Tests for ThemeManager
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { ThemeManager } from "../src/theme/ThemeManager";
import { defaultTheme, Theme } from "../src/theme/types";

describe("ThemeManager", () => {
    beforeEach(() => {
        // Clear styles from root
        document.documentElement.setAttribute("style", "");
    });

    it("should initialize with default theme", () => {
        const manager = new ThemeManager();
        expect(manager.getTheme().id).toBe(defaultTheme.id);
    });

    it("should apply theme tokens to CSS variables", () => {
        new ThemeManager(defaultTheme);
        const style = document.documentElement.style;

        expect(style.getPropertyValue("--genui-color-primary")).toBe(defaultTheme.tokens.colors.primary);
        expect(style.getPropertyValue("--genui-font-family")).toBe(defaultTheme.tokens.typography.fontFamily);
    });

    it("should update theme and CSS variables", async () => {
        const manager = new ThemeManager();
        const customTheme: Theme = {
            ...defaultTheme,
            id: "custom",
            tokens: {
                ...defaultTheme.tokens,
                colors: {
                    ...defaultTheme.tokens.colors,
                    primary: "#ff0000",
                },
            },
        };

        await manager.setTheme(customTheme);

        expect(manager.getTheme().id).toBe("custom");
        expect(document.documentElement.style.getPropertyValue("--genui-color-primary")).toBe("#ff0000");
    });
});
