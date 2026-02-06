/**
 * Theme system types and models
 */

export interface ColorPalette {
    primary: string;
    secondary: string;
    background: string;
    surface: string;
    text: string;
    textSecondary: string;
    border: string;
    error: string;
    success: string;
    warning: string;
    info: string;
}

export interface Typography {
    fontFamily: string;
    fontSizeBase: string;
    fontWeightNormal: string;
    fontWeightMedium: string;
    fontWeightBold: string;
}

export interface Spacing {
    unit: number;
    small: string;
    medium: string;
    large: string;
}

export interface DesignTokens {
    colors: ColorPalette;
    typography: Typography;
    spacing: Spacing;
    borderRadius: {
        small: string;
        medium: string;
        large: string;
        full: string;
    };
}

export interface Theme {
    id: string;
    name: string;
    tokens: DesignTokens;
    metadata?: Record<string, unknown>;
}

export const defaultTheme: Theme = {
    id: "default-light",
    name: "Default Light",
    tokens: {
        colors: {
            primary: "#2563eb", // blue-600
            secondary: "#64748b", // slate-500
            background: "#ffffff",
            surface: "#f8fafc", // slate-50
            text: "#0f172a", // slate-900
            textSecondary: "#475569", // slate-600
            border: "#e2e8f0", // slate-200
            error: "#ef4444", // red-500
            success: "#22c55e", // green-500
            warning: "#f59e0b", // amber-500
            info: "#3b82f6", // blue-500
        },
        typography: {
            fontFamily: "Inter, system-ui, Avenir, Helvetica, Arial, sans-serif",
            fontSizeBase: "16px",
            fontWeightNormal: "400",
            fontWeightMedium: "500",
            fontWeightBold: "700",
        },
        spacing: {
            unit: 4,
            small: "8px",
            medium: "16px",
            large: "24px",
        },
        borderRadius: {
            small: "0.125rem",
            medium: "0.375rem",
            large: "0.5rem",
            full: "9999px",
        },
    },
};
