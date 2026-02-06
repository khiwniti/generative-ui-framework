/**
 * Form component implementation
 */

import React, { ReactNode, FormEvent } from "react";

interface FormProps {
    onSubmit?: string;
    children: ReactNode;
    className?: string;
}

export const Form: React.FC<FormProps> = ({
    onSubmit,
    children,
    className = "",
}) => {
    const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
        e.preventDefault();
        // In a real implementation, this would trigger the onSubmit handler
        console.log("Form submitted:", onSubmit);
    };

    const classes = [
        "flex flex-col gap-[var(--genui-spacing-medium)]",
        className,
    ].join(" ");

    return (
        <form onSubmit={handleSubmit} className={classes}>
            {children}
        </form>
    );
};

export default Form;
