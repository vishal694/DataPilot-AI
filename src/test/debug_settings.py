import config.settings as settings_module

print("Module:", settings_module)
print("Module path:", settings_module.__file__)

print(
    "Has Settings class:",
    hasattr(settings_module, "Settings")
)

print(
    "Has settings instance:",
    hasattr(settings_module, "settings")
)

if hasattr(settings_module, "settings"):

    print("Instance:", settings_module.settings)

    print(
        "MAX_RESULT_ROWS:",
        settings_module.settings.MAX_RESULT_ROWS
    )