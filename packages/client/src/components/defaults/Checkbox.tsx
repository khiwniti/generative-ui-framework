import React from "react";

export interface CheckboxProps {
    label: string;
    checked?: boolean;
    onChange?: (checked: boolean) => void;
    required?: boolean;
    disabled?: boolean;
    className?: string;
}

/**
 * Standard checkbox component
 */
export const Checkbox: React.FC<CheckboxProps> = ({
    label,
    checked = false,
    onChange,
    required = false,
    disabled = false,
    className = "",
}) => {
    return (
        <div className="flex items-center">
            <input
                type="checkbox"
                checked={checked}
                onChange={(e) => onChange?.(e.target.checked)}
                required={required}
                disabled={disabled}
                className={`h-4 w-4 text-[var(--genui-color-primary)] border-[var(--genui-color-border)] rounded-[var(--genui-radius-small)] focus:ring-[var(--genui-color-primary)] disabled:opacity-50 ${className}`}
            />
            <span className="ml-2 text-sm text-[var(--genui-color-text)]">
                {label}
                {required && <span className="text-[var(--genui-color-error)] ml-1">*</span>}
            </span>
        </div>
    );
};

export default Checkbox;
