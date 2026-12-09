/** Password-style input with an eye button that shows or hides the typed value. Hidden by default. */
function SecretInput(props: ComponentProps<'input'>) {
    const [visible, setVisible] = useState(false);

    return (
        <div className="campaign-builder-form__secret">
            <input {...props} type={visible ? 'text' : 'password'} autoComplete="new-password" />
            <button
                type="button"
                className="campaign-builder-form__secret-toggle"
                aria-label={visible ? 'Hide value' : 'Show value'}
                aria-pressed={visible}
                onClick={() => setVisible((current) => !current)}
            >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    {visible ? (
                        <>
                            <path d="M17.94 17.94A10.94 10.94 0 0 1 12 20c-7 0-11-8-11-8a18.5 18.5 0 0 1 5.06-5.94" />
                            <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19" />
                            <line x1="1" y1="1" x2="23" y2="23" />
                        </>
                    ) : (
                        <>
                            <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                            <circle cx="12" cy="12" r="3" />
                        </>
                    )}
                </svg>
            </button>
        </div>
    );
}





{CAMPAIGN_SECRET_NAMES.map((name) => (
    <div key={name} className="campaign-builder-form__field">
        <label htmlFor={`secret-${name}`}>{name}</label>
        <SecretInput id={`secret-${name}`} {...register(`secrets.${name}`)} />
        {errors.secrets?.[name] && (
            <span className="campaign-builder-form__error">{errors.secrets[name]?.message}</span>
        )}
    </div>
))}



.campaign-builder-form__secret {
    position: relative;
    display: flex;
}

.campaign-builder-form__secret input {
    flex: 1;
    min-width: 0;
    padding-right: 2.5rem;
}

.campaign-builder-form__secret-toggle {
    position: absolute;
    top: 0;
    right: 0;
    bottom: 0;
    width: 2.5rem;
    display: flex;
    align-items: center;
    justify-content: center;
    border: none;
    background: transparent;
    color: var(--text-dim);
    cursor: pointer;
}

.campaign-builder-form__secret-toggle:hover,
.campaign-builder-form__secret-toggle:focus-visible {
    color: var(--primary);
}
