/**
 * Card component implementation
 */

import React, { ReactNode } from "react";

interface CardProps {
    title?: string;
    subtitle?: string;
    children?: ReactNode;
    footer?: string;
    variant?: "default" | "bordered" | "elevated";
    className?: string;
}

export const Card: React.FC<CardProps> = ({
    title,
    subtitle,
    children,
    footer,
    variant = "default",
    className = "",
}) => {
    const variantStyles = {
        default: "bg-[var(--genui-color-background)] border-[var(--genui-color-border)]",
        bordered: "bg-transparent border-[var(--genui-color-border)]",
        elevated: "bg-[var(--genui-color-background)] shadow-md border-transparent",
    };

    const classes = [
        "border rounded-[var(--genui-radius-large)] overflow-hidden",
        variantStyles[variant],
        className,
    ].join(" ");

    return (
        <div className={classes}>
            {(title || subtitle) && (
                <div className="px-6 py-4 border-b border-[var(--genui-color-border)]">
                    {title && <h3 className="text-lg font-bold text-[var(--genui-color-text)]">{title}</h3>}
                    {subtitle && <p className="text-sm text-[var(--genui-color-textSecondary)]">{subtitle}</p>}
                </div>
            )}
            <div className="px-6 py-4">{children}</div>
            {footer && (
                <div className="px-6 py-4 bg-[var(--genui-color-surface)] border-t border-[var(--genui-color-border)]">
                    {footer}
                </div>
            )}
        </div>
    );
};

export default Card;
