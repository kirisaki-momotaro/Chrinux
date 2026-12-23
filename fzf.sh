# Shared by the base shell hook and the standalone Zsh toolkit.
[[ $- == *i* ]] && command -v fzf >/dev/null || return 0
# Use a compact picker and respect existing fzf preferences.
if [[ -z ${FZF_DEFAULT_OPTS+x} && -z ${FZF_DEFAULT_OPTS_FILE+x} ]]; then
    export FZF_DEFAULT_OPTS='--height=45% --layout=reverse --border=rounded --info=inline'
    if [[ -z ${NO_COLOR:-} ]]; then
        FZF_DEFAULT_OPTS+=' --color=hl:cyan,hl+:cyan,pointer:yellow,marker:green,prompt:yellow'
    fi
fi

if [[ -n ${ZSH_VERSION:-} ]]; then
    typeset -f fzf-history-widget >/dev/null && return 0
    _chrinux_shell=zsh
elif [[ -n ${BASH_VERSION:-} ]]; then
    typeset -f __fzf_history__ >/dev/null && return 0
    _chrinux_shell=bash
else
    return 0
fi
# Older distro packages provide key bindings as files instead of embedding them.
if _chrinux_keys=$(command fzf "--$_chrinux_shell" 2>/dev/null); then
    eval "$_chrinux_keys"
else
    for _chrinux_keys in /usr/share/{doc/fzf/examples,fzf,fzf/shell,fzf/shell-bindings}/key-bindings."$_chrinux_shell"; do
        if [[ -r $_chrinux_keys ]]; then
            source "$_chrinux_keys"
            break
        fi
    done
fi
unset _chrinux_keys _chrinux_shell
