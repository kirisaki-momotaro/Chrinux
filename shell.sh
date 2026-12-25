# Sourced by interactive Bash and Zsh.
_lcc_bin=$HOME/.local/share/linux-custom-commands/bin
case ":$PATH:" in
    *:"$_lcc_bin":*) ;;
    *) export PATH="$_lcc_bin:$PATH" ;;
esac
if [[ $OSTYPE == darwin* && :$PATH: != *":$HOME/.local/bin:"* ]]; then
    export PATH="$PATH:$HOME/.local/bin"
fi
read -r _lcc_overwrite < "$_lcc_bin/../overwrite"
if [ "$_lcc_overwrite" = yes ]; then
    for _lcc_file in "$_lcc_bin"/*; do
        unalias "${_lcc_file##*/}" 2>/dev/null || :
        unset -f "${_lcc_file##*/}" 2>/dev/null || :
    done
    export PATH="$_lcc_bin:${PATH#"$_lcc_bin:"}"
fi

if [ "$(command -v openrepo)" = "$_lcc_bin/openrepo" ]; then
    function openrepo {
        command openrepo "$@" || return $?
        if [[ $- == *i* ]] && [ -z "$(jobs -p)" ]; then
            exit
        fi
    }
    if [ -n "${BASH_VERSION:-}" ]; then
        _lcc_complete() {
            local name
            COMPREPLY=()
            while IFS= read -r name; do
                [[ $name == "${COMP_WORDS[COMP_CWORD]}"* ]] && COMPREPLY+=("$name")
            done < <(command openrepo --complete)
        }
        complete -o filenames -o default -F _lcc_complete openrepo
    elif [ -n "${ZSH_VERSION:-}" ]; then
        if ! typeset -f compdef >/dev/null; then
            autoload -Uz compinit
            compinit
        fi
        _lcc_complete() {
            local -a repos
            repos=("${(@f)$(command openrepo --complete)}")
            _alternative 'repos:project:compadd -a repos' 'dirs:directory:_directories'
        }
        compdef _lcc_complete openrepo
    fi
fi

if [ "$(command -v ai)" -ef "$_lcc_bin/ai" ]; then
    command -v aic >/dev/null || alias aic='ai -c'
    command -v aie >/dev/null || alias aie='ai -e'
    if ! command -v airn >/dev/null; then
        function airn {
            local generated
            [ "$#" -gt 0 ] || return 2
            generated=$(ai -c "$@") || return
            printf '▶ %s\n' "$generated"
            eval "$generated"
        }
    fi
    if ! command -v aiask >/dev/null; then
        function aiask {
            local generated explanation reply
            [ "$#" -gt 0 ] || return 2
            generated=$(ai -c "$@") || return
            explanation=$(ai -e "$generated") || return
            printf 'Command: %s\nMeaning: %s\nRun it? [y/N] ' "$generated" "$explanation"
            read -r reply && [[ $reply == [Yy] ]] && eval "$generated"
        }
    fi
fi
if [[ -r $_lcc_bin/../fzf.sh ]]; then . "$_lcc_bin/../fzf.sh"; fi
unset _lcc_bin _lcc_file _lcc_overwrite
