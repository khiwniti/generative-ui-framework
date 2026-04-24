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
    onSubmit: _onSubmit,
    children,
    className = "",
}) => {
    const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
        e.preventDefault();
        // onSubmit is the registered action name; UI action registry dispatches it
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
