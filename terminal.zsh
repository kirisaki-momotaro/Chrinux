# Loaded after the user's own theme, aliases and Chrinux shell integration.
[[ -o interactive && -z ${_chrinux_terminal_loaded:-} ]] || return 0
typeset -g _chrinux_terminal_loaded=1
typeset _chrinux_plugins=${${(%):-%x}:A:h}

# Keep the existing PATH order, including language managers and custom tools.
[[ :$PATH: == *":$HOME/.local/bin:"* ]] || path+=("$HOME/.local/bin")
if (( ! $+functions[compdef] )); then
    autoload -Uz compinit
    compinit -i
fi
if [[ -z ${ZSH_THEME:-} && $PROMPT == '%m%# ' ]]; then
    PROMPT='%F{cyan}%~%f %(?.%F{green}.%F{red})%#%f '
fi
if [[ -z ${HISTFILE:-} ]]; then
    HISTFILE=${ZDOTDIR:-$HOME}/.zsh_history
    HISTSIZE=20000
    SAVEHIST=10000
    setopt append_history hist_ignore_dups hist_ignore_space
fi

# Honour user-defined shortcuts and Debian's alternate binary names.
if (( $+commands[batcat] )) && ! whence bat >/dev/null; then alias bat=batcat; fi
if (( $+commands[fdfind] )) && ! whence fd >/dev/null; then alias fd=fdfind; fi
if (( $+commands[eza] )); then
    whence ll >/dev/null || alias ll='eza -lah --group-directories-first --git'
    whence lt >/dev/null || alias lt='eza --tree --level=2 --group-directories-first'
fi
if (( $+commands[zoxide] )) && ! whence z >/dev/null && ! whence zi >/dev/null; then
    eval "$(command zoxide init zsh)"
fi

# Use a compact picker and respect existing fzf preferences.
if [[ -z ${FZF_DEFAULT_OPTS+x} && -z ${FZF_DEFAULT_OPTS_FILE+x} ]]; then
    export FZF_DEFAULT_OPTS='--height=45% --layout=reverse --border=rounded --info=inline'
    if [[ -z ${NO_COLOR:-} ]]; then
        FZF_DEFAULT_OPTS+=' --color=hl:cyan,hl+:cyan,pointer:yellow,marker:green,prompt:yellow'
    fi
fi

# New fzf builds embed the Zsh bindings. Older packages ship them separately.
if (( $+commands[fzf] && ! $+functions[fzf-history-widget] )); then
    if _chrinux_keys=$(command fzf --zsh 2>/dev/null); then
        eval "$_chrinux_keys"
    else
        for _chrinux_keys in /usr/share/{doc/fzf/examples,fzf,fzf/shell,fzf/shell-bindings}/key-bindings.zsh; do
            if [[ -r $_chrinux_keys ]]; then
                source "$_chrinux_keys"
                break
            fi
        done
    fi
    unset _chrinux_keys
fi

# Reuse plugins already loaded by Oh My Zsh or another framework.
if (( ! $+functions[enable-fzf-tab] )) && [[ $(bindkey '^I') == *' expand-or-complete' ]]; then
    source "$_chrinux_plugins/fzf-tab/fzf-tab.plugin.zsh"
fi
if (( ! $+functions[_zsh_autosuggest_start] )); then
    source "$_chrinux_plugins/zsh-autosuggestions/zsh-autosuggestions.zsh"
fi
# Syntax highlighting needs to see the widgets registered above.
if (( ! $+functions[_zsh_highlight] )); then
    source "$_chrinux_plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh"
fi
unset _chrinux_plugins
