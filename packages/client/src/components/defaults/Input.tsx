import React from "react";

export interface InputProps {
    label?: string;
    type?: "text" | "email" | "password" | "number" | "tel" | "url";
    placeholder?: string;
    value?: string;
    onChange?: (value: string) => void;
    error?: string;
    required?: boolean;
    disabled?: boolean;
    className?: string;
    id?: string;
}

/**
 * Standard input component
 */
export const Input: React.FC<InputProps> = ({
    label,
    type = "text",
    placeholder,
    value,
    onChange,
    error,
    required = false,
    disabled = false,
    className = "",
    id,
}) => {
    return (
        <div className="w-full">
            {label && (
                <label
                    htmlFor={id}
                    className="block text-sm font-medium text-[var(--genui-color-text)] mb-1"
                >
                    {label}
                    {required && <span className="text-[var(--genui-color-error)] ml-1">*</span>}
                </label>
            )}
            <input
                id={id}
                type={type}
                value={value}
                onChange={(e) => onChange?.(e.target.value)}
                placeholder={placeholder}
                required={required}
                disabled={disabled}
                className={`w-full px-3 py-2 bg-[var(--genui-color-background)] border-[var(--genui-color-border)] rounded-[var(--genui-radius-medium)] text-[var(--genui-color-text)] placeholder-[var(--genui-color-textSecondary)] focus:outline-none focus:ring-2 focus:ring-[var(--genui-color-primary)] focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed ${error ? "border-[var(--genui-color-error)]" : "border"
                    } ${className}`}
            />
            {error && (
                <p className="mt-1 text-xs text-[var(--genui-color-error)]">
                    {error}
                </p>
            )}
        </div>
    );
};

export default Input;
