/**
 * Container component implementation
 */

import React, { ReactNode } from "react";

interface ContainerProps {
    layout?: "flex" | "grid";
    direction?: "row" | "column";
    gap?: number;
    align?: "start" | "center" | "end" | "stretch";
    justify?: "start" | "center" | "end" | "between" | "around";
    children: ReactNode;
    className?: string;
}

export const Container: React.FC<ContainerProps> = ({
    layout = "flex",
    direction = "row",
    gap = 4,
    align = "start",
    justify = "start",
    children,
    className = "",
}) => {
    const classes = [
        layout === "flex" ? "flex" : "grid",
        `gap-[var(--genui-spacing-${gap})]`,
        className,
    ];

    if (layout === "flex") {
        classes.push(
            direction === "row" ? "flex-row" : "flex-col",
            align === "start" ? "items-start" : align === "center" ? "items-center" : align === "end" ? "items-end" : "items-stretch",
            justify === "start" ? "justify-start" : justify === "center" ? "justify-center" : justify === "end" ? "justify-end" : justify === "between" ? "justify-between" : "justify-around",
        );
    }

    return (
        <div className={classes.join(" ")}>
            {children}
        </div>
    );
};

export default Container;
