<!--
  ProfileVoiceIcon — the icon of one voice of the asset profile, from the one shared list (`profileVoiceIcons.ts`, 87 B1,
  D-17). Decorative: the voice's label beside it names it. It publishes `data-voice-icon` (the voice's key), the handle
  the tests read.
-->
<script lang="ts">
    import {profileVoiceIcon} from './profileVoiceIcons';

    interface Props {
        voiceKey: string;
        size?: number;
        class?: string;
    }

    let {voiceKey, size = 14, class: className = ''}: Props = $props();

    const Icon = $derived(profileVoiceIcon(voiceKey));
</script>

<span class="inline-flex shrink-0 items-center {className}" data-voice-icon={voiceKey} aria-hidden="true"><Icon {size} /></span>
