import React from "react";

export interface SelectOption {
    label: string;
    value: string;
}

export interface SelectProps {
    label?: string;
    placeholder?: string;
    value?: string;
    options: SelectOption[];
    onChange?: (value: string) => void;
    error?: string;
    required?: boolean;
    disabled?: boolean;
    className?: string;
    id?: string;
}

/**
 * Standard select dropdown component
 */
export const Select: React.FC<SelectProps> = ({
    label,
    placeholder,
    value,
    options,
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
            <select
                id={id}
                value={value}
                onChange={(e) => onChange?.(e.target.value)}
                required={required}
                disabled={disabled}
                className={`w-full px-3 py-2 bg-[var(--genui-color-background)] border-[var(--genui-color-border)] rounded-[var(--genui-radius-medium)] text-[var(--genui-color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--genui-color-primary)] focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed ${error ? "border-[var(--genui-color-error)]" : "border"
                    } ${className}`}
            >
                {placeholder && (
                    <option value="" disabled>
                        {placeholder}
                    </option>
                )}
                {options.map((option) => (
                    <option key={option.value} value={option.value}>
                        {option.label}
                    </option>
                ))}
            </select>
            {error && (
                <p className="mt-1 text-xs text-[var(--genui-color-error)]">
                    {error}
                </p>
            )}
        </div>
    );
};

export default Select;
