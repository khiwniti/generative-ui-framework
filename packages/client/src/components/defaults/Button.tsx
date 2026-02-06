/**
 * Button component implementation
 */

import React from "react";

interface ButtonProps {
    label: string;
    variant?: "primary" | "secondary" | "destructive" | "ghost";
    size?: "small" | "medium" | "large";
    disabled?: boolean;
    onClick?: string;
    className?: string;
}

export const Button: React.FC<ButtonProps> = ({
    label,
    variant = "primary",
    size = "medium",
    disabled = false,
    className = "",
}) => {
    const variantStyles = {
        primary: "bg-[var(--genui-color-primary)] text-white hover:opacity-90",
        secondary: "bg-[var(--genui-color-secondary)] text-white hover:opacity-90",
        destructive: "bg-[var(--genui-color-error)] text-white hover:opacity-90",
        ghost: "bg-transparent text-[var(--genui-color-text)] hover:bg-[var(--genui-color-surface)]",
    };

    const sizeStyles = {
        small: "px-2 py-1 text-sm",
        medium: "px-4 py-2 text-base",
        large: "px-6 py-3 text-lg",
    };

    const baseStyles = "inline-flex items-center justify-center font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--genui-color-primary)] disabled:pointer-events-none disabled:opacity-50";
    const radiusStyle = "rounded-[var(--genui-radius-medium)]";

    const classes = [
        baseStyles,
        radiusStyle,
        variantStyles[variant],
        sizeStyles[size],
        className,
    ].join(" ");

    return (
        <button
            type="button"
            className={classes}
            disabled={disabled}
            aria-label={label}
        >
            {label}
        </button>
    );
};

export default Button;
