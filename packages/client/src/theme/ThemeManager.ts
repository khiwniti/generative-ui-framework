/**
 * ThemeManager - Manages application themes and design tokens
 */

import { Theme, DesignTokens, defaultTheme } from "./types";
import { StateManager } from "../state/StateManager";

export class ThemeManager {
    private currentTheme: Theme;
    private stateManager?: StateManager;
    private readonly THEME_KEY = "system:theme";

    constructor(initialTheme: Theme = defaultTheme, stateManager?: StateManager) {
        this.currentTheme = initialTheme;
        this.stateManager = stateManager;

        // If stateManager is provided, try to load theme from state
        if (this.stateManager) {
            const savedTheme = this.stateManager.get<Theme>(this.THEME_KEY);
            if (savedTheme) {
                this.currentTheme = savedTheme;
            }

            // Subscribe to theme changes
            this.stateManager.subscribe(this.THEME_KEY, (_key, newValue) => {
                if (newValue && typeof newValue === "object") {
                    this.currentTheme = newValue as Theme;
                    this.applyThemeToCSS();
                }
            });
        }

        this.applyThemeToCSS();
    }

    /**
     * Get current theme
     */
    getTheme(): Theme {
        return this.currentTheme;
    }

    /**
     * Set current theme
     */
    async setTheme(theme: Theme): Promise<void> {
        this.currentTheme = theme;
        this.applyThemeToCSS();

        if (this.stateManager) {
            await this.stateManager.set(this.THEME_KEY, theme);
        }
    }

    /**
     * Get specific tokens
     */
    getTokens(): DesignTokens {
        return this.currentTheme.tokens;
    }

    /**
     * Apply theme tokens to CSS custom properties (variables)
     */
    private applyThemeToCSS(): void {
        const { colors, typography, spacing, borderRadius } = this.currentTheme.tokens;
        const root = document.documentElement;

        // Apply colors
        Object.entries(colors).forEach(([key, value]) => {
            root.style.setProperty(`--genui-color-${key}`, value);
        });

        // Apply typography
        root.style.setProperty("--genui-font-family", typography.fontFamily);
        root.style.setProperty("--genui-font-size-base", typography.fontSizeBase);
        root.style.setProperty("--genui-font-weight-normal", typography.fontWeightNormal);
        root.style.setProperty("--genui-font-weight-medium", typography.fontWeightMedium);
        root.style.setProperty("--genui-font-weight-bold", typography.fontWeightBold);

        // Apply spacing
        root.style.setProperty("--genui-spacing-unit", `${spacing.unit}px`);
        root.style.setProperty("--genui-spacing-small", spacing.small);
        root.style.setProperty("--genui-spacing-medium", spacing.medium);
        root.style.setProperty("--genui-spacing-large", spacing.large);

        // Apply border radius
        root.style.setProperty("--genui-radius-small", borderRadius.small);
        root.style.setProperty("--genui-radius-medium", borderRadius.medium);
        root.style.setProperty("--genui-radius-large", borderRadius.large);
        root.style.setProperty("--genui-radius-full", borderRadius.full);
    }
}
