import React from "react";

export interface TextProps {
    children: React.ReactNode;
    variant?: "h1" | "h2" | "h3" | "h4" | "h5" | "h6" | "body" | "caption" | "label";
    align?: "left" | "center" | "right";
    color?: string;
    className?: string;
}

/**
 * Text component for typography
 */
export const Text: React.FC<TextProps> = ({
    children,
    variant = "body",
    align = "left",
    color,
    className = "",
}) => {
    const variantStyles = {
        h1: "text-4xl font-bold text-[var(--genui-color-text)]",
        h2: "text-3xl font-bold text-[var(--genui-color-text)]",
        h3: "text-2xl font-semibold text-[var(--genui-color-text)]",
        h4: "text-xl font-semibold text-[var(--genui-color-text)]",
        h5: "text-lg font-medium text-[var(--genui-color-text)]",
        h6: "text-base font-medium text-[var(--genui-color-text)]",
        body: "text-base text-[var(--genui-color-text)]",
        caption: "text-sm text-[var(--genui-color-textSecondary)]",
        label: "text-sm font-medium text-[var(--genui-color-text)]",
    };

    const alignStyles = {
        left: "text-left",
        center: "text-center",
        right: "text-right",
    };

    const classes = [
        variantStyles[variant],
        alignStyles[align],
        className,
    ].filter(Boolean).join(" ");

    const style = color ? { color } : undefined;

    switch (variant) {
        case "h1":
            return <h1 className={classes} style={style}>{children}</h1>;
        case "h2":
            return <h2 className={classes} style={style}>{children}</h2>;
        case "h3":
            return <h3 className={classes} style={style}>{children}</h3>;
        case "h4":
            return <h4 className={classes} style={style}>{children}</h4>;
        case "h5":
            return <h5 className={classes} style={style}>{children}</h5>;
        case "h6":
            return <h6 className={classes} style={style}>{children}</h6>;
        case "caption":
            return <p className={classes} style={style}>{children}</p>;
        case "label":
            return <label className={classes} style={style}>{children}</label>;
        case "body":
        default:
            return <p className={classes} style={style}>{children}</p>;
    }
};

export default Text;
