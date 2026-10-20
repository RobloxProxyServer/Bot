# -*- coding: utf-8 -*-
"""
Discord Script Obfuscator Bot
Author  : @shantipriyapal
API Host: ObfuscaterHub (primary) + Rubis (fallback for /loadstring)
Encoding: UTF-8
"""

import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import asyncio
import os
import random
import re
import string
from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "Bot is alive!"

def run_web():
    app.run(host='0.0.0.0', port=int(os.getenv("PORT", 8080)))

def keep_alive():
    t = Thread(target=run_web)
    t.start()

# -- ENV ----------------------------------------------------------------------
BOT_TOKEN      = os.getenv("DISCORD_TOKEN")
WEB_API_CREATE = os.getenv("WEB_API_CREATE")
API_KEY        = os.getenv("API_KEY")        # x-api-key header for /api/create
TOPGG_TOKEN    = os.getenv("TOPGG_TOKEN")

# Website integration (/connect, /panel, /myscripts, verify-key embeds) —
# WEB_BASE_URL is the site root (e.g. https://obfuscatorhub.onrender.com),
# BOT_API_SECRET must match the BOT_API_SECRET env var set on the website
# (see discordbot.js — every bot-authed route checks the x-bot-secret header
# against it). Falls back to stripping "/api/create" off WEB_API_CREATE if
# WEB_BASE_URL isn't set explicitly, since that's almost always the site root.
WEB_BASE_URL   = os.getenv("WEB_BASE_URL") or (WEB_API_CREATE.rsplit("/api/create", 1)[0] if WEB_API_CREATE else None)
BOT_API_SECRET = os.getenv("BOT_API_SECRET")

if not BOT_TOKEN or not WEB_API_CREATE or not TOPGG_TOKEN:
    raise RuntimeError("Missing env vars: DISCORD_TOKEN / WEB_API_CREATE / TOPGG_TOKEN")
if not API_KEY:
    print("⚠️  WARNING: API_KEY not set — /api/create calls will be rejected by server")
if not BOT_API_SECRET:
    print("⚠️  WARNING: BOT_API_SECRET not set — /connect, /panel, /myscripts and verify-key embeds will not work")

# -- BOT ----------------------------------------------------------------------
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

active_users: set[int] = set()
DM_LINK   = "https://discord.com/channels/@me/1470683063871868931"
OWNER_ID  = 955429990386786304
BOT_ID    = 1470675749861199963
VOTE_LINK = f"https://top.gg/bot/{BOT_ID}/vote"

# =============================================================================
#  TRANSLATIONS  (languages most used on Discord in 2025-2026)
#  Keys match Discord locale strings: https://discord.com/developers/docs/reference
#  All strings are NATIVE Unicode -- file MUST be saved as UTF-8.
# =============================================================================
STRINGS: dict[str, dict[str, str]] = {

    # -- English (US) ---------------------------------------------------------
    "en-US": {
        "send_script":    "📄 **Send your script or file**\n• Paste text **OR** upload any file type\n⏱️ Session expires in 5 minutes",
        "send_password":  "🔐 **Send a password for this script**",
        "protecting":     "🔐 **Protecting Script**",
        "uploading":      "⏳ Uploading your file…",
        "decode_fail":    "❌ Could not read your file. Make sure it contains readable text.",
        "upload_fail":    "❌ Upload failed. Please try again later.",
        "api_fail":       "❌ Both APIs failed. Please try again later.",
        "protect_fail":   "❌ An error occurred while protecting your script.\nPlease try again later.",
        "timeout":        "⏰ Session expired. Please run the command again.",
        "active_session": "❌ You already have an active session.",
        "vote_title":     "⭐ Vote Required",
        "vote_desc":      "You need to vote for the bot to use this command.\n\n🔗 Vote here: {vote_link}\n\nAfter voting, run the command again.",
        "obf_title":      "🔒 Script Obfuscated",
        "obf_desc":       "Your script is protected.\n\n🔑 A password is required to use it.",
        "obf_password":   "🔑 Password",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Upload Complete",
        "ls_desc":        "Your file was uploaded to Rubiš.\nThe loadstring below loads it directly — no key in URL, read-only.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Enjoying the bot?** Voting helps it grow and stay free!",
        "check_dms":      "**📩 Check your DMs to continue**",
        "copy_ls":        "Copy Loadstring",
        "view_raw":       "View Raw",
        "vote_btn":       "Vote on Top.gg",
        "vote_for_bot":   "⭐ Vote for the Bot",
        "help_server":    "Help Server",
        "credits":        "Credits",
        "edit_script":    "Edit Script",
        "valid_ls":       "✅ Loadstring is valid and reachable!",
        "invalid_ls":     "❌ Loadstring URL is not reachable. The scrap may have been deleted.",
        "edit_prompt":  "📝 **Check your DMs — send your new script or file there.**",
        "edit_send_new":  "📄 **Send your new script or file**\n• Paste text **OR** upload any file\n⏱️ You have 5 minutes",
        "edit_saving":  "⏳ Saving changes…",
        "edit_success":  "✅ Scrap updated successfully! The loadstring URL stays the same.",
        "edit_fail":  "❌ Edit failed. Please try again.",
        "not_your_scrap":  "❌ Only the person who uploaded this can edit or delete it.",
        "delete_confirm":  "🗑️ **Are you sure you want to permanently delete this scrap?**\nThis cannot be undone.",
        "delete_success":  "✅ Scrap deleted successfully.",
        "delete_fail":  "❌ Delete failed. Please try again.",
        "delete_cancelled":  "❌ Deletion cancelled.",
        "edit_web_hint":  "Open in Rubiš editor",
        "edit_bot_hint":  "Use the ✏️ Edit button below to update content via bot",
        "delete_label":  "Delete Scrap",
        "delete_bot_hint":  "Use the 🗑️ Delete button below to permanently remove this scrap",
    },

    # -- English (UK) ---------------------------------------------------------
    "en-GB": {
        "send_script":    "📄 **Send your script or file**\n• Paste text **OR** upload any file type\n⏱️ Session expires in 5 minutes",
        "send_password":  "🔐 **Send a password for this script**",
        "protecting":     "🔐 **Protecting Script**",
        "uploading":      "⏳ Uploading your file…",
        "decode_fail":    "❌ Could not read your file. Make sure it contains readable text.",
        "upload_fail":    "❌ Upload failed. Please try again later.",
        "api_fail":       "❌ Both APIs failed. Please try again later.",
        "protect_fail":   "❌ An error occurred whilst protecting your script.\nPlease try again later.",
        "timeout":        "⏰ Session expired. Please run the command again.",
        "active_session": "❌ You already have an active session.",
        "vote_title":     "⭐ Vote Required",
        "vote_desc":      "You need to vote for the bot to use this command.\n\n🔗 Vote here: {vote_link}\n\nAfter voting, run the command again.",
        "obf_title":      "🔒 Script Obfuscated",
        "obf_desc":       "Your script is protected.\n\n🔑 A password is required to use it.",
        "obf_password":   "🔑 Password",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Upload Complete",
        "ls_desc":        "Your file was uploaded to Rubiš.\nThe loadstring below loads it directly — no key in URL, read-only.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Enjoying the bot?** Voting helps it grow and stay free!",
        "check_dms":      "**📩 Check your DMs to continue**",
        "copy_ls":        "Copy Loadstring",
        "view_raw":       "View Raw",
        "vote_btn":       "Vote on Top.gg",
        "vote_for_bot":   "⭐ Vote for the Bot",
        "help_server":    "Help Server",
        "credits":        "Credits",
        "edit_script":    "Edit Script",
        "valid_ls":       "✅ Loadstring is valid and reachable!",
        "invalid_ls":     "❌ Loadstring URL is not reachable.",
        "edit_prompt":  "📝 **Check your DMs — send your new script or file there.**",
        "edit_send_new":  "📄 **Send your new script or file**\n• Paste text **OR** upload any file\n⏱️ You have 5 minutes",
        "edit_saving":  "⏳ Saving changes…",
        "edit_success":  "✅ Scrap updated successfully! The loadstring URL stays the same.",
        "edit_fail":  "❌ Edit failed. Please try again.",
        "not_your_scrap":  "❌ Only the person who uploaded this can edit or delete it.",
        "delete_confirm":  "🗑️ **Are you sure you want to permanently delete this scrap?**\nThis cannot be undone.",
        "delete_success":  "✅ Scrap deleted successfully.",
        "delete_fail":  "❌ Delete failed. Please try again.",
        "delete_cancelled":  "❌ Deletion cancelled.",
        "edit_web_hint":  "Open in Rubiš editor",
        "edit_bot_hint":  "Use the ✏️ Edit button below to update content via bot",
        "delete_label":  "Delete Scrap",
        "delete_bot_hint":  "Use the 🗑️ Delete button below to permanently remove this scrap",
    },

    # -- Spanish ---------------------------------------------------------------
    "es-ES": {
        "send_script":    "📄 **Envía tu script o archivo**\n• Pega texto **O** sube cualquier tipo de archivo\n⏱️ La sesión expira en 5 minutos",
        "send_password":  "🔐 **Envía una contraseña para este script**",
        "protecting":     "🔐 **Protegiendo Script**",
        "uploading":      "⏳ Subiendo tu archivo…",
        "decode_fail":    "❌ No se pudo leer el archivo. Asegúrate de que contiene texto.",
        "upload_fail":    "❌ Error al subir. Inténtalo de nuevo más tarde.",
        "api_fail":       "❌ Ambas APIs fallaron. Inténtalo más tarde.",
        "protect_fail":   "❌ Error al proteger el script.\nInténtalo más tarde.",
        "timeout":        "⏰ Sesión expirada. Usa el comando de nuevo.",
        "active_session": "❌ Ya tienes una sesión activa.",
        "vote_title":     "⭐ Voto Requerido",
        "vote_desc":      "Debes votar por el bot para usar este comando.\n\n🔗 Vota aquí: {vote_link}\n\nTras votar, ejecuta el comando de nuevo.",
        "obf_title":      "🔒 Script Ofuscado",
        "obf_desc":       "Tu script está protegido.\n\n🔑 Se requiere contraseña para usarlo.",
        "obf_password":   "🔑 Contraseña",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Subida Completa",
        "ls_desc":        "Tu archivo fue subido a Rubiš.\nEl loadstring de abajo lo carga directamente — sin clave en URL, solo lectura.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **¿Te gusta el bot?** ¡Votar ayuda a que crezca y sea gratis!",
        "check_dms":      "**📩 Revisa tus DMs para continuar**",
        "copy_ls":        "Copiar Loadstring",
        "view_raw":       "Ver Raw",
        "vote_btn":       "Votar en Top.gg",
        "vote_for_bot":   "⭐ Votar por el Bot",
        "help_server":    "Servidor de Ayuda",
        "credits":        "Créditos",
        "edit_script":    "Editar Script",
        "valid_ls":       "✅ ¡El loadstring es válido y accesible!",
        "invalid_ls":     "❌ La URL del loadstring no es accesible.",
        "edit_prompt":  "📝 **Revisa tus DMs — envía tu nuevo script o archivo ahí.**",
        "edit_send_new":  "📄 **Envía tu nuevo script o archivo**\n• Pega texto **O** sube cualquier archivo\n⏱️ Tienes 5 minutos",
        "edit_saving":  "⏳ Guardando cambios…",
        "edit_success":  "✅ ¡Scrap actualizado con éxito! La URL del loadstring sigue igual.",
        "edit_fail":  "❌ Error al editar. Inténtalo de nuevo.",
        "not_your_scrap":  "❌ Solo la persona que subió esto puede editarlo o eliminarlo.",
        "delete_confirm":  "🗑️ **¿Seguro que quieres eliminar este scrap permanentemente?**\nEsto no se puede deshacer.",
        "delete_success":  "✅ Scrap eliminado con éxito.",
        "delete_fail":  "❌ Error al eliminar. Inténtalo de nuevo.",
        "delete_cancelled":  "❌ Eliminación cancelada.",
        "edit_web_hint":  "Abrir en el editor de Rubiš",
        "edit_bot_hint":  "Usa el botón ✏️ Editar abajo para actualizar el contenido",
        "delete_label":  "Eliminar Scrap",
        "delete_bot_hint":  "Usa el botón 🗑️ Eliminar abajo para borrar este scrap permanentemente",
    },

    # -- Portuguese (Brazil) ---------------------------------------------------
    "pt-BR": {
        "send_script":    "📄 **Envie seu script ou arquivo**\n• Cole texto **OU** envie qualquer tipo de arquivo\n⏱️ A sessão expira em 5 minutos",
        "send_password":  "🔐 **Envie uma senha para este script**",
        "protecting":     "🔐 **Protegendo Script**",
        "uploading":      "⏳ Enviando seu arquivo…",
        "decode_fail":    "❌ Não foi possível ler o arquivo. Certifique-se de que contém texto.",
        "upload_fail":    "❌ Falha no envio. Tente novamente mais tarde.",
        "api_fail":       "❌ Ambas as APIs falharam. Tente mais tarde.",
        "protect_fail":   "❌ Erro ao proteger o script.\nTente novamente mais tarde.",
        "timeout":        "⏰ Sessão expirada. Use o comando novamente.",
        "active_session": "❌ Você já tem uma sessão ativa.",
        "vote_title":     "⭐ Voto Necessário",
        "vote_desc":      "Vote no bot para usar este comando.\n\n🔗 Vote aqui: {vote_link}\n\nApós votar, execute o comando novamente.",
        "obf_title":      "🔒 Script Ofuscado",
        "obf_desc":       "Seu script está protegido.\n\n🔑 Uma senha é necessária para usá-lo.",
        "obf_password":   "🔑 Senha",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Upload Completo",
        "ls_desc":        "Seu arquivo foi enviado ao Rubiš.\nO loadstring abaixo o carrega diretamente — sem chave na URL, somente leitura.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Gostando do bot?** Votar ajuda a crescer e mantê-lo gratuito!",
        "check_dms":      "**📩 Verifique suas DMs para continuar**",
        "copy_ls":        "Copiar Loadstring",
        "view_raw":       "Ver Raw",
        "vote_btn":       "Votar no Top.gg",
        "vote_for_bot":   "⭐ Votar no Bot",
        "help_server":    "Servidor de Ajuda",
        "credits":        "Créditos",
        "edit_script":    "Editar Script",
        "valid_ls":       "✅ Loadstring válido e acessível!",
        "invalid_ls":     "❌ A URL do loadstring não está acessível.",
        "edit_prompt":  "📝 **Verifique seus DMs — envie seu novo script ou arquivo lá.**",
        "edit_send_new":  "📄 **Envie seu novo script ou arquivo**\n• Cole texto **OU** envie qualquer arquivo\n⏱️ Você tem 5 minutos",
        "edit_saving":  "⏳ Salvando alterações…",
        "edit_success":  "✅ Scrap atualizado com sucesso! A URL do loadstring continua a mesma.",
        "edit_fail":  "❌ Falha ao editar. Tente novamente.",
        "not_your_scrap":  "❌ Apenas quem fez o upload pode editar ou excluir.",
        "delete_confirm":  "🗑️ **Tem certeza que deseja excluir permanentemente este scrap?**\nIsso não pode ser desfeito.",
        "delete_success":  "✅ Scrap excluído com sucesso.",
        "delete_fail":  "❌ Falha ao excluir. Tente novamente.",
        "delete_cancelled":  "❌ Exclusão cancelada.",
        "edit_web_hint":  "Abrir no editor do Rubiš",
        "edit_bot_hint":  "Use o botão ✏️ Editar abaixo para atualizar o conteúdo",
        "delete_label":  "Excluir Scrap",
        "delete_bot_hint":  "Use o botão 🗑️ Excluir abaixo para remover este scrap permanentemente",
    },

    # -- French ----------------------------------------------------------------
    "fr": {
        "send_script":    "📄 **Envoie ton script ou fichier**\n• Colle du texte **OU** envoie n'importe quel fichier\n⏱️ La session expire dans 5 minutes",
        "send_password":  "🔐 **Envoie un mot de passe pour ce script**",
        "protecting":     "🔐 **Protection du Script**",
        "uploading":      "⏳ Envoi de ton fichier…",
        "decode_fail":    "❌ Impossible de lire le fichier. Vérifie qu'il contient du texte.",
        "upload_fail":    "❌ Échec de l'envoi. Réessaie plus tard.",
        "api_fail":       "❌ Les deux APIs ont échoué. Réessaie plus tard.",
        "protect_fail":   "❌ Erreur lors de la protection du script.\nRéessaie plus tard.",
        "timeout":        "⏰ Session expirée. Utilise à nouveau la commande.",
        "active_session": "❌ Tu as déjà une session active.",
        "vote_title":     "⭐ Vote Requis",
        "vote_desc":      "Tu dois voter pour le bot pour utiliser cette commande.\n\n🔗 Vote ici : {vote_link}\n\nAprès le vote, relance la commande.",
        "obf_title":      "🔒 Script Obfusqué",
        "obf_desc":       "Ton script est protégé.\n\n🔑 Un mot de passe est requis pour l'utiliser.",
        "obf_password":   "🔑 Mot de passe",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Envoi Terminé",
        "ls_desc":        "Ton fichier a été envoyé sur Rubiš.\nLe loadstring ci-dessous le charge directement — sans clé dans l'URL, lecture seule.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Tu apprécies le bot ?** Voter l'aide à grandir et reste gratuit !",
        "check_dms":      "**📩 Vérifie tes DMs pour continuer**",
        "copy_ls":        "Copier Loadstring",
        "view_raw":       "Voir Raw",
        "vote_btn":       "Voter sur Top.gg",
        "vote_for_bot":   "⭐ Voter pour le Bot",
        "help_server":    "Serveur d'aide",
        "credits":        "Crédits",
        "edit_script":    "Modifier le Script",
        "valid_ls":       "✅ Loadstring valide et accessible !",
        "invalid_ls":     "❌ L'URL du loadstring n'est pas accessible.",
        "edit_prompt":  "📝 **Vérifie tes DMs — envoie ton nouveau script ou fichier là-bas.**",
        "edit_send_new":  "📄 **Envoie ton nouveau script ou fichier**\n• Colle du texte **OU** envoie n'importe quel fichier\n⏱️ Tu as 5 minutes",
        "edit_saving":  "⏳ Sauvegarde en cours…",
        "edit_success":  "✅ Scrap mis à jour ! L'URL du loadstring reste la même.",
        "edit_fail":  "❌ Échec de la modification. Réessaie.",
        "not_your_scrap":  "❌ Seule la personne qui a uploadé ceci peut le modifier ou le supprimer.",
        "delete_confirm":  "🗑️ **Es-tu sûr de vouloir supprimer définitivement ce scrap ?**\nCette action est irréversible.",
        "delete_success":  "✅ Scrap supprimé avec succès.",
        "delete_fail":  "❌ Échec de la suppression. Réessaie.",
        "delete_cancelled":  "❌ Suppression annulée.",
        "edit_web_hint":  "Ouvrir dans l'éditeur Rubiš",
        "edit_bot_hint":  "Utilise le bouton ✏️ Modifier ci-dessous pour mettre à jour le contenu",
        "delete_label":  "Supprimer le Scrap",
        "delete_bot_hint":  "Utilise le bouton 🗑️ Supprimer ci-dessous pour effacer définitivement ce scrap",
    },

    # -- German ----------------------------------------------------------------
    "de": {
        "send_script":    "📄 **Sende dein Skript oder deine Datei**\n• Text einfügen **ODER** beliebige Datei hochladen\n⏱️ Sitzung läuft in 5 Minuten ab",
        "send_password":  "🔐 **Sende ein Passwort für dieses Skript**",
        "protecting":     "🔐 **Skript wird geschützt**",
        "uploading":      "⏳ Datei wird hochgeladen…",
        "decode_fail":    "❌ Datei konnte nicht gelesen werden. Stelle sicher, dass sie Text enthält.",
        "upload_fail":    "❌ Upload fehlgeschlagen. Bitte versuche es später.",
        "api_fail":       "❌ Beide APIs sind fehlgeschlagen. Bitte versuche es später.",
        "protect_fail":   "❌ Fehler beim Schützen des Skripts.\nBitte versuche es später.",
        "timeout":        "⏰ Sitzung abgelaufen. Benutze den Befehl erneut.",
        "active_session": "❌ Du hast bereits eine aktive Sitzung.",
        "vote_title":     "⭐ Abstimmung Erforderlich",
        "vote_desc":      "Du musst für den Bot abstimmen, um diesen Befehl zu benutzen.\n\n🔗 Hier abstimmen: {vote_link}\n\nNach der Abstimmung führe den Befehl erneut aus.",
        "obf_title":      "🔒 Skript Verschleiert",
        "obf_desc":       "Dein Skript ist geschützt.\n\n🔑 Zum Benutzen ist ein Passwort erforderlich.",
        "obf_password":   "🔑 Passwort",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Upload Abgeschlossen",
        "ls_desc":        "Deine Datei wurde auf Rubiš hochgeladen.\nDer Loadstring unten lädt sie direkt — kein Schlüssel in URL, schreibgeschützt.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Gefällt dir der Bot?** Abstimmen hilft ihm zu wachsen und kostenlos zu bleiben!",
        "check_dms":      "**📩 Prüfe deine DMs, um fortzufahren**",
        "copy_ls":        "Loadstring kopieren",
        "view_raw":       "Raw ansehen",
        "vote_btn":       "Auf Top.gg abstimmen",
        "vote_for_bot":   "⭐ Für den Bot abstimmen",
        "help_server":    "Hilfe-Server",
        "credits":        "Mitwirkende",
        "edit_script":    "Skript bearbeiten",
        "valid_ls":       "✅ Loadstring ist gültig und erreichbar!",
        "invalid_ls":     "❌ Die Loadstring-URL ist nicht erreichbar.",
        "edit_prompt":  "📝 **Prüfe deine DMs — sende dort dein neues Skript oder deine Datei.**",
        "edit_send_new":  "📄 **Sende dein neues Skript oder deine Datei**\n• Text einfügen **ODER** beliebige Datei hochladen\n⏱️ Du hast 5 Minuten",
        "edit_saving":  "⏳ Änderungen werden gespeichert…",
        "edit_success":  "✅ Scrap erfolgreich aktualisiert! Die Loadstring-URL bleibt gleich.",
        "edit_fail":  "❌ Bearbeitung fehlgeschlagen. Bitte versuche es erneut.",
        "not_your_scrap":  "❌ Nur die Person, die dies hochgeladen hat, kann es bearbeiten oder löschen.",
        "delete_confirm":  "🗑️ **Bist du sicher, dass du diesen Scrap dauerhaft löschen möchtest?**\nDies kann nicht rückgängig gemacht werden.",
        "delete_success":  "✅ Scrap erfolgreich gelöscht.",
        "delete_fail":  "❌ Löschen fehlgeschlagen. Bitte versuche es erneut.",
        "delete_cancelled":  "❌ Löschung abgebrochen.",
        "edit_web_hint":  "Im Rubiš-Editor öffnen",
        "edit_bot_hint":  "Nutze die ✏️ Bearbeiten-Schaltfläche unten, um den Inhalt zu aktualisieren",
        "delete_label":  "Scrap löschen",
        "delete_bot_hint":  "Nutze die 🗑️ Löschen-Schaltfläche unten, um diesen Scrap dauerhaft zu entfernen",
    },

    # -- Russian ---------------------------------------------------------------
    "ru": {
        "send_script":    "📄 **Отправьте скрипт или файл**\n• Вставьте текст **или** загрузите любой файл\n⏱️ Сессия истечёт через 5 минут",
        "send_password":  "🔐 **Отправьте пароль для этого скрипта**",
        "protecting":     "🔐 **Защита скрипта**",
        "uploading":      "⏳ Загрузка файла…",
        "decode_fail":    "❌ Не удалось прочитать файл. Убедитесь, что он содержит текст.",
        "upload_fail":    "❌ Ошибка загрузки. Попробуйте позже.",
        "api_fail":       "❌ Оба API недоступны. Попробуйте позже.",
        "protect_fail":   "❌ Ошибка при защите скрипта.\nПопробуйте позже.",
        "timeout":        "⏰ Сессия истекла. Используйте команду снова.",
        "active_session": "❌ У вас уже есть активная сессия.",
        "vote_title":     "⭐ Требуется Голосование",
        "vote_desc":      "Проголосуйте за бота, чтобы использовать эту команду.\n\n🔗 Голосовать здесь: {vote_link}\n\nПосле голосования запустите команду снова.",
        "obf_title":      "🔒 Скрипт Защищён",
        "obf_desc":       "Ваш скрипт защищён.\n\n🔑 Для использования требуется пароль.",
        "obf_password":   "🔑 Пароль",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Загрузка Завершена",
        "ls_desc":        "Ваш файл загружен на Rubiš.\nLoadstring ниже загрузит его напрямую — без ключа в URL, только чтение.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Нравится бот?** Голосование помогает ему расти и оставаться бесплатным!",
        "check_dms":      "**📩 Проверьте личные сообщения для продолжения**",
        "copy_ls":        "Скопировать Loadstring",
        "view_raw":       "Смотреть Raw",
        "vote_btn":       "Голосовать на Top.gg",
        "vote_for_bot":   "⭐ Голосовать за бота",
        "help_server":    "Сервер помощи",
        "credits":        "Авторы",
        "edit_script":    "Редактировать скрипт",
        "valid_ls":       "✅ Loadstring действителен и доступен!",
        "invalid_ls":     "❌ URL loadstring недоступен.",
        "edit_prompt":  "📝 **Проверьте личные сообщения — отправьте туда новый скрипт или файл.**",
        "edit_send_new":  "📄 **Отправьте новый скрипт или файл**\n• Вставьте текст **или** загрузите любой файл\n⏱️ У вас 5 минут",
        "edit_saving":  "⏳ Сохранение изменений…",
        "edit_success":  "✅ Скрипт обновлён! URL loadstring остался прежним.",
        "edit_fail":  "❌ Ошибка редактирования. Попробуйте снова.",
        "not_your_scrap":  "❌ Только загрузивший может редактировать или удалять.",
        "delete_confirm":  "🗑️ **Вы уверены, что хотите безвозвратно удалить этот скрипт?**\nОтменить нельзя.",
        "delete_success":  "✅ Скрипт успешно удалён.",
        "delete_fail":  "❌ Ошибка удаления. Попробуйте снова.",
        "delete_cancelled":  "❌ Удаление отменено.",
        "edit_web_hint":  "Открыть в редакторе Rubiš",
        "edit_bot_hint":  "Нажмите кнопку ✏️ Редактировать ниже для обновления содержимого",
        "delete_label":  "Удалить скрипт",
        "delete_bot_hint":  "Нажмите кнопку 🗑️ Удалить ниже для безвозвратного удаления",
    },

    # -- Japanese --------------------------------------------------------------
    "ja": {
        "send_script":    "📄 **スクリプトまたはファイルを送ってください**\n• テキストを貼り付け **または** 任意のファイルをアップロード\n⏱️ セッションは5分で終了します",
        "send_password":  "🔐 **このスクリプトのパスワードを送ってください**",
        "protecting":     "🔐 **スクリプトを保護中**",
        "uploading":      "⏳ ファイルをアップロード中…",
        "decode_fail":    "❌ ファイルを読み取れませんでした。テキストが含まれているか確認してください。",
        "upload_fail":    "❌ アップロードに失敗しました。後でもう一度お試しください。",
        "api_fail":       "❌ 両方のAPIが失敗しました。後でもう一度お試しください。",
        "protect_fail":   "❌ スクリプトの保護中にエラーが発生しました。\n後でもう一度お試しください。",
        "timeout":        "⏰ セッションが切れました。コマンドを再度使用してください。",
        "active_session": "❌ すでにアクティブなセッションがあります。",
        "vote_title":     "⭐ 投票が必要です",
        "vote_desc":      "このコマンドを使用するにはボットに投票してください。\n\n🔗 こちらで投票: {vote_link}\n\n投票後、コマンドを再実行してください。",
        "obf_title":      "🔒 スクリプトが保護されました",
        "obf_desc":       "スクリプトが保護されました。\n\n🔑 使用するにはパスワードが必要です。",
        "obf_password":   "🔑 パスワード",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ アップロード完了",
        "ls_desc":        "ファイルをRubiš にアップロードしました。\n下のloadstringで直接読み込めます — URLにキーなし、読み取り専用。",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **ボットを気に入っていただけましたか？** 投票でボットの成長と無料維持を応援できます！",
        "check_dms":      "**📩 続けるにはDMを確認してください**",
        "copy_ls":        "Loadstringをコピー",
        "view_raw":       "Rawを見る",
        "vote_btn":       "Top.ggで投票",
        "vote_for_bot":   "⭐ ボットに投票",
        "help_server":    "ヘルプサーバー",
        "credits":        "クレジット",
        "edit_script":    "スクリプトを編集",
        "valid_ls":       "✅ Loadstringは有効でアクセス可能です！",
        "invalid_ls":     "❌ LoadstringのURLにアクセスできません。",
        "edit_prompt":  "📝 **DMを確認してください — 新しいスクリプトまたはファイルをそちらに送ってください。**",
        "edit_send_new":  "📄 **新しいスクリプトまたはファイルを送ってください**\n• テキストを貼り付け **または** 任意のファイルをアップロード\n⏱️ 5分あります",
        "edit_saving":  "⏳ 変更を保存中…",
        "edit_success":  "✅ スクラップが更新されました！loadstringのURLは変わりません。",
        "edit_fail":  "❌ 編集に失敗しました。もう一度お試しください。",
        "not_your_scrap":  "❌ アップロードした本人のみ編集・削除できます。",
        "delete_confirm":  "🗑️ **このスクラップを完全に削除してよろしいですか？**\n元に戻せません。",
        "delete_success":  "✅ スクラップが正常に削除されました。",
        "delete_fail":  "❌ 削除に失敗しました。もう一度お試しください。",
        "delete_cancelled":  "❌ 削除がキャンセルされました。",
        "edit_web_hint":  "Rubišエディターで開く",
        "edit_bot_hint":  "下の ✏️ 編集 ボタンでコンテンツを更新できます",
        "delete_label":  "スクラップを削除",
        "delete_bot_hint":  "下の 🗑️ 削除 ボタンでこのスクラップを完全に削除できます",
    },

    # -- Chinese Simplified ----------------------------------------------------
    "zh-CN": {
        "send_script":    "📄 **发送你的脚本或文件**\n• 粘贴文本 **或** 上传任意文件\n⏱️ 会话将在5分钟后过期",
        "send_password":  "🔐 **为该脚本发送一个密码**",
        "protecting":     "🔐 **正在保护脚本**",
        "uploading":      "⏳ 正在上传文件…",
        "decode_fail":    "❌ 无法读取文件，请确保它包含文本。",
        "upload_fail":    "❌ 上传失败，请稍后重试。",
        "api_fail":       "❌ 两个API均失败，请稍后重试。",
        "protect_fail":   "❌ 保护脚本时出错。\n请稍后重试。",
        "timeout":        "⏰ 会话已过期，请重新使用命令。",
        "active_session": "❌ 你已经有一个活动会话。",
        "vote_title":     "⭐ 需要投票",
        "vote_desc":      "你需要为机器人投票才能使用此命令。\n\n🔗 在此投票: {vote_link}\n\n投票后，重新运行命令。",
        "obf_title":      "🔒 脚本已保护",
        "obf_desc":       "你的脚本已受到保护。\n\n🔑 使用时需要密码。",
        "obf_password":   "🔑 密码",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ 上传完成",
        "ls_desc":        "你的文件已上传至 Rubiš。\n下方的 loadstring 将直接加载它 — URL 中无密钥，只读。",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **喜欢这个机器人吗？** 投票帮助它成长并保持免费！",
        "check_dms":      "**📩 请查看你的私信以继续**",
        "copy_ls":        "复制 Loadstring",
        "view_raw":       "查看 Raw",
        "vote_btn":       "在 Top.gg 上投票",
        "vote_for_bot":   "⭐ 为机器人投票",
        "help_server":    "帮助服务器",
        "credits":        "制作人员",
        "edit_script":    "编辑脚本",
        "valid_ls":       "✅ Loadstring 有效且可访问！",
        "invalid_ls":     "❌ Loadstring URL 无法访问。",
        "edit_prompt":  "📝 **查看你的私信 — 在那里发送你的新脚本或文件。**",
        "edit_send_new":  "📄 **发送你的新脚本或文件**\n• 粘贴文本 **或** 上传任意文件\n⏱️ 你有5分钟",
        "edit_saving":  "⏳ 正在保存更改…",
        "edit_success":  "✅ Scrap 更新成功！loadstring URL 保持不变。",
        "edit_fail":  "❌ 编辑失败，请重试。",
        "not_your_scrap":  "❌ 只有上传者才能编辑或删除。",
        "delete_confirm":  "🗑️ **确定要永久删除此 scrap 吗？**\n此操作无法撤销。",
        "delete_success":  "✅ Scrap 删除成功。",
        "delete_fail":  "❌ 删除失败，请重试。",
        "delete_cancelled":  "❌ 删除已取消。",
        "edit_web_hint":  "在 Rubiš 编辑器中打开",
        "edit_bot_hint":  "使用下方 ✏️ 编辑 按钮通过机器人更新内容",
        "delete_label":  "删除 Scrap",
        "delete_bot_hint":  "使用下方 🗑️ 删除 按钮永久移除此 scrap",
    },

    # -- Chinese Traditional ---------------------------------------------------
    "zh-TW": {
        "send_script":    "📄 **傳送你的腳本或檔案**\n• 貼上文字 **或** 上傳任何檔案\n⏱️ 工作階段將在5分鐘後過期",
        "send_password":  "🔐 **為此腳本傳送一個密碼**",
        "protecting":     "🔐 **正在保護腳本**",
        "uploading":      "⏳ 正在上傳檔案…",
        "decode_fail":    "❌ 無法讀取檔案，請確保它包含文字。",
        "upload_fail":    "❌ 上傳失敗，請稍後再試。",
        "api_fail":       "❌ 兩個API均失敗，請稍後再試。",
        "protect_fail":   "❌ 保護腳本時發生錯誤。\n請稍後再試。",
        "timeout":        "⏰ 工作階段已過期，請重新使用命令。",
        "active_session": "❌ 你已有一個活動工作階段。",
        "vote_title":     "⭐ 需要投票",
        "vote_desc":      "你需要為機器人投票才能使用此命令。\n\n🔗 在此投票: {vote_link}\n\n投票後，重新執行命令。",
        "obf_title":      "🔒 腳本已保護",
        "obf_desc":       "你的腳本已受到保護。\n\n🔑 使用時需要密碼。",
        "obf_password":   "🔑 密碼",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ 上傳完成",
        "ls_desc":        "你的檔案已上傳至 Rubiš。\n下方的 loadstring 將直接載入它 — URL 中無金鑰，唯讀。",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **喜歡這個機器人嗎？** 投票幫助它成長並保持免費！",
        "check_dms":      "**📩 請查看你的私訊以繼續**",
        "copy_ls":        "複製 Loadstring",
        "view_raw":       "檢視 Raw",
        "vote_btn":       "在 Top.gg 上投票",
        "vote_for_bot":   "⭐ 為機器人投票",
        "help_server":    "幫助伺服器",
        "credits":        "製作人員",
        "edit_script":    "編輯腳本",
        "valid_ls":       "✅ Loadstring 有效且可訪問！",
        "invalid_ls":     "❌ Loadstring URL 無法訪問。",
        "edit_prompt":  "📝 **查看你的私訊 — 在那裡傳送你的新腳本或檔案。**",
        "edit_send_new":  "📄 **傳送你的新腳本或檔案**\n• 貼上文字 **或** 上傳任何檔案\n⏱️ 你有5分鐘",
        "edit_saving":  "⏳ 正在儲存變更…",
        "edit_success":  "✅ Scrap 更新成功！loadstring URL 保持不變。",
        "edit_fail":  "❌ 編輯失敗，請重試。",
        "not_your_scrap":  "❌ 只有上傳者才能編輯或刪除。",
        "delete_confirm":  "🗑️ **確定要永久刪除此 scrap 嗎？**\n此操作無法撤銷。",
        "delete_success":  "✅ Scrap 刪除成功。",
        "delete_fail":  "❌ 刪除失敗，請重試。",
        "delete_cancelled":  "❌ 刪除已取消。",
        "edit_web_hint":  "在 Rubiš 編輯器中開啟",
        "edit_bot_hint":  "使用下方 ✏️ 編輯 按鈕透過機器人更新內容",
        "delete_label":  "刪除 Scrap",
        "delete_bot_hint":  "使用下方 🗑️ 刪除 按鈕永久移除此 scrap",
    },

    # -- Korean ----------------------------------------------------------------
    "ko": {
        "send_script":    "📄 **스크립트 또는 파일을 보내세요**\n• 텍스트를 붙여넣거나 **또는** 아무 파일이나 업로드하세요\n⏱️ 세션이 5분 후 만료됩니다",
        "send_password":  "🔐 **이 스크립트의 비밀번호를 보내세요**",
        "protecting":     "🔐 **스크립트 보호 중**",
        "uploading":      "⏳ 파일 업로드 중…",
        "decode_fail":    "❌ 파일을 읽을 수 없습니다. 텍스트가 포함되어 있는지 확인하세요.",
        "upload_fail":    "❌ 업로드 실패. 나중에 다시 시도해 주세요.",
        "api_fail":       "❌ 두 API 모두 실패했습니다. 나중에 다시 시도해 주세요.",
        "protect_fail":   "❌ 스크립트 보호 중 오류가 발생했습니다.\n나중에 다시 시도해 주세요.",
        "timeout":        "⏰ 세션이 만료되었습니다. 명령어를 다시 사용하세요.",
        "active_session": "❌ 이미 활성 세션이 있습니다.",
        "vote_title":     "⭐ 투표 필요",
        "vote_desc":      "이 명령어를 사용하려면 봇에 투표해야 합니다.\n\n🔗 여기서 투표: {vote_link}\n\n투표 후 명령어를 다시 실행하세요.",
        "obf_title":      "🔒 스크립트 난독화 완료",
        "obf_desc":       "스크립트가 보호되었습니다.\n\n🔑 사용하려면 비밀번호가 필요합니다.",
        "obf_password":   "🔑 비밀번호",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ 업로드 완료",
        "ls_desc":        "파일이 Rubiš에 업로드되었습니다.\n아래 loadstring으로 직접 로드할 수 있습니다 — URL에 키 없음, 읽기 전용.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **봇이 마음에 드시나요?** 투표는 봇의 성장과 무료 유지에 도움이 됩니다!",
        "check_dms":      "**📩 계속하려면 DM을 확인하세요**",
        "copy_ls":        "Loadstring 복사",
        "view_raw":       "Raw 보기",
        "vote_btn":       "Top.gg에서 투표",
        "vote_for_bot":   "⭐ 봇에 투표",
        "help_server":    "도움말 서버",
        "credits":        "크레딧",
        "edit_script":    "스크립트 편집",
        "valid_ls":       "✅ Loadstring이 유효하고 접근 가능합니다!",
        "invalid_ls":     "❌ Loadstring URL에 접근할 수 없습니다.",
        "edit_prompt":  "📝 **DM을 확인하세요 — 새 스크립트나 파일을 거기에 보내세요.**",
        "edit_send_new":  "📄 **새 스크립트 또는 파일을 보내세요**\n• 텍스트를 붙여넣거나 **또는** 아무 파일이나 업로드하세요\n⏱️ 5분이 있습니다",
        "edit_saving":  "⏳ 변경사항 저장 중…",
        "edit_success":  "✅ Scrap이 성공적으로 업데이트되었습니다! loadstring URL은 동일합니다.",
        "edit_fail":  "❌ 편집에 실패했습니다. 다시 시도해 주세요.",
        "not_your_scrap":  "❌ 업로드한 사람만 편집하거나 삭제할 수 있습니다.",
        "delete_confirm":  "🗑️ **이 scrap을 영구적으로 삭제하시겠습니까?**\n되돌릴 수 없습니다.",
        "delete_success":  "✅ Scrap이 성공적으로 삭제되었습니다.",
        "delete_fail":  "❌ 삭제에 실패했습니다. 다시 시도해 주세요.",
        "delete_cancelled":  "❌ 삭제가 취소되었습니다.",
        "edit_web_hint":  "Rubiš 편집기에서 열기",
        "edit_bot_hint":  "아래 ✏️ 편집 버튼으로 봇을 통해 내용을 업데이트하세요",
        "delete_label":  "Scrap 삭제",
        "delete_bot_hint":  "아래 🗑️ 삭제 버튼으로 이 scrap을 영구적으로 삭제하세요",
    },

    # -- Arabic ----------------------------------------------------------------
    "ar": {
        "send_script":    "📄 **أرسل سكريبتك أو ملفك**\n• الصق النص **أو** أرسل أي نوع من الملفات\n⏱️ تنتهي الجلسة بعد 5 دقائق",
        "send_password":  "🔐 **أرسل كلمة مرور لهذا السكريبت**",
        "protecting":     "🔐 **جاري حماية السكريبت**",
        "uploading":      "⏳ جاري رفع الملف…",
        "decode_fail":    "❌ تعذّر قراءة الملف. تأكد من أنه يحتوي على نص.",
        "upload_fail":    "❌ فشل الرفع. حاول مرة أخرى لاحقاً.",
        "api_fail":       "❌ فشل كلا الـ API. حاول مرة أخرى لاحقاً.",
        "protect_fail":   "❌ حدث خطأ أثناء الحماية.\nحاول مرة أخرى لاحقاً.",
        "timeout":        "⏰ انتهت الجلسة. استخدم الأمر مرة أخرى.",
        "active_session": "❌ لديك جلسة نشطة بالفعل.",
        "vote_title":     "⭐ التصويت مطلوب",
        "vote_desc":      "يجب التصويت للبوت لاستخدام هذا الأمر.\n\n🔗 صوّت هنا: {vote_link}\n\nبعد التصويت، شغّل الأمر مرة أخرى.",
        "obf_title":      "🔒 السكريبت محمي",
        "obf_desc":       "سكريبتك محمي الآن.\n\n🔑 كلمة مرور مطلوبة لاستخدامه.",
        "obf_password":   "🔑 كلمة المرور",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ اكتمل الرفع",
        "ls_desc":        "تم رفع ملفك على Rubiš.\nالـ loadstring أدناه سيحمّله مباشرة — بدون مفتاح في الرابط، للقراءة فقط.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **تستمتع بالبوت؟** التصويت يساعده على النمو ويبقيه مجانياً!",
        "check_dms":      "**📩 تحقق من رسائلك الخاصة للمتابعة**",
        "copy_ls":        "نسخ Loadstring",
        "view_raw":       "عرض Raw",
        "vote_btn":       "صوّت على Top.gg",
        "vote_for_bot":   "⭐ صوّت للبوت",
        "help_server":    "سيرفر الدعم",
        "credits":        "الفضل",
        "edit_script":    "تعديل السكريبت",
        "valid_ls":       "✅ الـ loadstring صالح ويمكن الوصول إليه!",
        "invalid_ls":     "❌ رابط الـ loadstring غير متاح.",
        "edit_prompt":  "📝 **تحقق من رسائلك الخاصة — أرسل سكريبتك أو ملفك الجديد هناك.**",
        "edit_send_new":  "📄 **أرسل سكريبتك أو ملفك الجديد**\n• الصق النص **أو** أرسل أي ملف\n⏱️ لديك 5 دقائق",
        "edit_saving":  "⏳ جاري حفظ التغييرات…",
        "edit_success":  "✅ تم تحديث السكراب بنجاح! رابط الـ loadstring يبقى كما هو.",
        "edit_fail":  "❌ فشل التعديل. حاول مرة أخرى.",
        "not_your_scrap":  "❌ فقط من قام برفعه يمكنه تعديله أو حذفه.",
        "delete_confirm":  "🗑️ **هل أنت متأكد من حذف هذا السكراب نهائياً؟**\nلا يمكن التراجع عن هذا.",
        "delete_success":  "✅ تم حذف السكراب بنجاح.",
        "delete_fail":  "❌ فشل الحذف. حاول مرة أخرى.",
        "delete_cancelled":  "❌ تم إلغاء الحذف.",
        "edit_web_hint":  "فتح في محرر Rubiš",
        "edit_bot_hint":  "استخدم زر ✏️ تعديل أدناه لتحديث المحتوى عبر البوت",
        "delete_label":  "حذف السكراب",
        "delete_bot_hint":  "استخدم زر 🗑️ حذف أدناه لإزالة هذا السكراب نهائياً",
    },

    # -- Hindi -----------------------------------------------------------------
    "hi": {
        "send_script":    "📄 **अपना स्क्रिप्ट या फ़ाइल भेजें**\n• टेक्स्ट पेस्ट करें **या** कोई भी फ़ाइल अपलोड करें\n⏱️ सेशन 5 मिनट में समाप्त होगा",
        "send_password":  "🔐 **इस स्क्रिप्ट के लिए एक पासवर्ड भेजें**",
        "protecting":     "🔐 **स्क्रिप्ट सुरक्षित हो रहा है**",
        "uploading":      "⏳ फ़ाइल अपलोड हो रही है…",
        "decode_fail":    "❌ फ़ाइल पढ़ी नहीं जा सकी। कृपया सुनिश्चित करें कि इसमें टेक्स्ट है।",
        "upload_fail":    "❌ अपलोड विफल हुआ। बाद में पुनः प्रयास करें।",
        "api_fail":       "❌ दोनों API विफल हो गए। बाद में पुनः प्रयास करें।",
        "protect_fail":   "❌ स्क्रिप्ट सुरक्षित करते समय त्रुटि हुई।\nबाद में पुनः प्रयास करें।",
        "timeout":        "⏰ सेशन समाप्त हो गया। कमांड फिर से उपयोग करें।",
        "active_session": "❌ आपका पहले से एक सक्रिय सेशन है।",
        "vote_title":     "⭐ वोट आवश्यक है",
        "vote_desc":      "इस कमांड का उपयोग करने के लिए बोट को वोट करें।\n\n🔗 यहाँ वोट करें: {vote_link}\n\nवोट करने के बाद, कमांड फिर से चलाएं।",
        "obf_title":      "🔒 स्क्रिप्ट सुरक्षित",
        "obf_desc":       "आपका स्क्रिप्ट सुरक्षित है।\n\n🔑 इसे उपयोग करने के लिए पासवर्ड आवश्यक है।",
        "obf_password":   "🔑 पासवर्ड",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ अपलोड पूर्ण",
        "ls_desc":        "आपकी फ़ाइल Rubiš पर अपलोड हो गई।\nनीचे दिया loadstring इसे सीधे लोड करेगा — URL में कोई कुंजी नहीं, केवल-पढ़ें।",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **बोट पसंद आया?** वोट करने से यह बढ़ता है और मुफ़्त रहता है!",
        "check_dms":      "**📩 जारी रखने के लिए अपने DM देखें**",
        "copy_ls":        "Loadstring कॉपी करें",
        "view_raw":       "Raw देखें",
        "vote_btn":       "Top.gg पर वोट करें",
        "vote_for_bot":   "⭐ बोट को वोट करें",
        "help_server":    "सहायता सर्वर",
        "credits":        "क्रेडिट",
        "edit_script":    "स्क्रिप्ट संपादित करें",
        "valid_ls":       "✅ Loadstring वैध और पहुँचयोग्य है!",
        "invalid_ls":     "❌ Loadstring URL पहुँचयोग्य नहीं है।",
        "edit_prompt":  "📝 **अपने DM चेक करें — वहाँ नया स्क्रिप्ट या फ़ाइल भेजें।**",
        "edit_send_new":  "📄 **नया स्क्रिप्ट या फ़ाइल भेजें**\n• टेक्स्ट पेस्ट करें **या** कोई भी फ़ाइल अपलोड करें\n⏱️ आपके पास 5 मिनट हैं",
        "edit_saving":  "⏳ बदलाव सहेजे जा रहे हैं…",
        "edit_success":  "✅ Scrap सफलतापूर्वक अपडेट हो गया! loadstring URL वही रहेगा।",
        "edit_fail":  "❌ संपादन विफल हुआ। पुनः प्रयास करें।",
        "not_your_scrap":  "❌ केवल अपलोड करने वाला ही संपादित या हटा सकता है।",
        "delete_confirm":  "🗑️ **क्या आप वाकई इस scrap को स्थायी रूप से हटाना चाहते हैं?**\nयह पूर्ववत नहीं किया जा सकता।",
        "delete_success":  "✅ Scrap सफलतापूर्वक हटा दिया गया।",
        "delete_fail":  "❌ हटाना विफल हुआ। पुनः प्रयास करें।",
        "delete_cancelled":  "❌ हटाना रद्द किया गया।",
        "edit_web_hint":  "Rubiš एडिटर में खोलें",
        "edit_bot_hint":  "नीचे ✏️ संपादन बटन से बोट के ज़रिए सामग्री अपडेट करें",
        "delete_label":  "Scrap हटाएं",
        "delete_bot_hint":  "नीचे 🗑️ हटाएं बटन से इस scrap को स्थायी रूप से हटाएं",
    },

    # -- Turkish ---------------------------------------------------------------
    "tr": {
        "send_script":    "📄 **Scriptini veya dosyayı gönder**\n• Metin yapıştır **VEYA** herhangi bir dosya yükle\n⏱️ Oturum 5 dakika içinde sona erer",
        "send_password":  "🔐 **Bu script için bir şifre gönder**",
        "protecting":     "🔐 **Script Korunuyor**",
        "uploading":      "⏳ Dosya yükleniyor…",
        "decode_fail":    "❌ Dosya okunamadı. İçinde metin bulunduğundan emin ol.",
        "upload_fail":    "❌ Yükleme başarısız. Lütfen daha sonra tekrar dene.",
        "api_fail":       "❌ Her iki API de başarısız oldu. Lütfen daha sonra tekrar dene.",
        "protect_fail":   "❌ Script korunurken hata oluştu.\nLütfen daha sonra tekrar dene.",
        "timeout":        "⏰ Oturum süresi doldu. Komutu tekrar kullan.",
        "active_session": "❌ Zaten aktif bir oturumun var.",
        "vote_title":     "⭐ Oy Gerekli",
        "vote_desc":      "Bu komutu kullanmak için bota oy ver.\n\n🔗 Buradan oy ver: {vote_link}\n\nOy verdikten sonra komutu tekrar çalıştır.",
        "obf_title":      "🔒 Script Gizlendi",
        "obf_desc":       "Scriptin korundu.\n\n🔑 Kullanmak için şifre gereklidir.",
        "obf_password":   "🔑 Şifre",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Yükleme Tamamlandı",
        "ls_desc":        "Dosyan Rubiš'e yüklendi.\nAşağıdaki loadstring onu doğrudan yükler — URL'de anahtar yok, salt okunur.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Botu beğendin mi?** Oy vermek büyümesine ve ücretsiz kalmasına yardımcı olur!",
        "check_dms":      "**📩 Devam etmek için DM'lerini kontrol et**",
        "copy_ls":        "Loadstring Kopyala",
        "view_raw":       "Raw Görüntüle",
        "vote_btn":       "Top.gg'de Oy Ver",
        "vote_for_bot":   "⭐ Bot İçin Oy Ver",
        "help_server":    "Yardım Sunucusu",
        "credits":        "Katkıda Bulunanlar",
        "edit_script":    "Scripti Düzenle",
        "valid_ls":       "✅ Loadstring geçerli ve erişilebilir!",
        "invalid_ls":     "❌ Loadstring URL'sine erişilemiyor.",
        "edit_prompt":  "📝 **DM'lerini kontrol et — yeni scriptini veya dosyanı oraya gönder.**",
        "edit_send_new":  "📄 **Yeni scriptini veya dosyayı gönder**\n• Metin yapıştır **VEYA** herhangi bir dosya yükle\n⏱️ 5 dakikan var",
        "edit_saving":  "⏳ Değişiklikler kaydediliyor…",
        "edit_success":  "✅ Scrap başarıyla güncellendi! Loadstring URL'si aynı kalır.",
        "edit_fail":  "❌ Düzenleme başarısız. Lütfen tekrar dene.",
        "not_your_scrap":  "❌ Yalnızca yükleyen kişi düzenleyebilir veya silebilir.",
        "delete_confirm":  "🗑️ **Bu scrapi kalıcı olarak silmek istediğinden emin misin?**\nBu işlem geri alınamaz.",
        "delete_success":  "✅ Scrap başarıyla silindi.",
        "delete_fail":  "❌ Silme başarısız. Lütfen tekrar dene.",
        "delete_cancelled":  "❌ Silme iptal edildi.",
        "edit_web_hint":  "Rubiš editöründe aç",
        "edit_bot_hint":  "İçeriği güncellemek için aşağıdaki ✏️ Düzenle butonunu kullan",
        "delete_label":  "Scrapi Sil",
        "delete_bot_hint":  "Bu scrapi kalıcı olarak kaldırmak için aşağıdaki 🗑️ Sil butonunu kullan",
    },

    # -- Indonesian ------------------------------------------------------------
    "id": {
        "send_script":    "📄 **Kirim skrip atau file kamu**\n• Tempel teks **ATAU** unggah file apa saja\n⏱️ Sesi berakhir dalam 5 menit",
        "send_password":  "🔐 **Kirim kata sandi untuk skrip ini**",
        "protecting":     "🔐 **Melindungi Skrip**",
        "uploading":      "⏳ Mengunggah file…",
        "decode_fail":    "❌ Tidak dapat membaca file. Pastikan berisi teks.",
        "upload_fail":    "❌ Gagal mengunggah. Coba lagi nanti.",
        "api_fail":       "❌ Kedua API gagal. Coba lagi nanti.",
        "protect_fail":   "❌ Terjadi kesalahan saat melindungi skrip.\nCoba lagi nanti.",
        "timeout":        "⏰ Sesi habis. Gunakan perintah lagi.",
        "active_session": "❌ Kamu sudah memiliki sesi aktif.",
        "vote_title":     "⭐ Vote Diperlukan",
        "vote_desc":      "Kamu harus vote bot untuk menggunakan perintah ini.\n\n🔗 Vote di sini: {vote_link}\n\nSetelah vote, jalankan perintah lagi.",
        "obf_title":      "🔒 Skrip Diobfuskasi",
        "obf_desc":       "Skripmu sudah dilindungi.\n\n🔑 Kata sandi diperlukan untuk menggunakannya.",
        "obf_password":   "🔑 Kata Sandi",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Unggahan Selesai",
        "ls_desc":        "File kamu berhasil diunggah ke Rubiš.\nLoadstring di bawah akan memuatnya langsung — tanpa kunci di URL, hanya baca.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Suka dengan bot ini?** Vote membantu bot berkembang dan tetap gratis!",
        "check_dms":      "**📩 Cek DM kamu untuk melanjutkan**",
        "copy_ls":        "Salin Loadstring",
        "view_raw":       "Lihat Raw",
        "vote_btn":       "Vote di Top.gg",
        "vote_for_bot":   "⭐ Vote untuk Bot",
        "help_server":    "Server Bantuan",
        "credits":        "Kredit",
        "edit_script":    "Edit Skrip",
        "valid_ls":       "✅ Loadstring valid dan dapat diakses!",
        "invalid_ls":     "❌ URL loadstring tidak dapat diakses.",
        "edit_prompt":  "📝 **Cek DM kamu — kirim skrip atau file baru kamu di sana.**",
        "edit_send_new":  "📄 **Kirim skrip atau file baru kamu**\n• Tempel teks **ATAU** unggah file apa saja\n⏱️ Kamu punya 5 menit",
        "edit_saving":  "⏳ Menyimpan perubahan…",
        "edit_success":  "✅ Scrap berhasil diperbarui! URL loadstring tetap sama.",
        "edit_fail":  "❌ Gagal mengedit. Coba lagi.",
        "not_your_scrap":  "❌ Hanya orang yang mengunggah yang bisa mengedit atau menghapus.",
        "delete_confirm":  "🗑️ **Yakin ingin menghapus scrap ini secara permanen?**\nTidak bisa dibatalkan.",
        "delete_success":  "✅ Scrap berhasil dihapus.",
        "delete_fail":  "❌ Gagal menghapus. Coba lagi.",
        "delete_cancelled":  "❌ Penghapusan dibatalkan.",
        "edit_web_hint":  "Buka di editor Rubiš",
        "edit_bot_hint":  "Gunakan tombol ✏️ Edit di bawah untuk memperbarui konten melalui bot",
        "delete_label":  "Hapus Scrap",
        "delete_bot_hint":  "Gunakan tombol 🗑️ Hapus di bawah untuk menghapus scrap ini secara permanen",
    },

    # -- Polish ----------------------------------------------------------------
    "pl": {
        "send_script":    "📄 **Wyślij swój skrypt lub plik**\n• Wklej tekst **LUB** prześlij dowolny plik\n⏱️ Sesja wygasa za 5 minut",
        "send_password":  "🔐 **Wyślij hasło do tego skryptu**",
        "protecting":     "🔐 **Ochrona skryptu**",
        "uploading":      "⏳ Przesyłanie pliku…",
        "decode_fail":    "❌ Nie można odczytać pliku. Upewnij się, że zawiera tekst.",
        "upload_fail":    "❌ Przesyłanie nie powiodło się. Spróbuj ponownie później.",
        "api_fail":       "❌ Oba API zawiodły. Spróbuj ponownie później.",
        "protect_fail":   "❌ Błąd podczas ochrony skryptu.\nSpróbuj ponownie później.",
        "timeout":        "⏰ Sesja wygasła. Użyj komendy ponownie.",
        "active_session": "❌ Masz już aktywną sesję.",
        "vote_title":     "⭐ Wymagane Głosowanie",
        "vote_desc":      "Musisz zagłosować na bota, aby użyć tej komendy.\n\n🔗 Głosuj tutaj: {vote_link}\n\nPo głosowaniu uruchom komendę ponownie.",
        "obf_title":      "🔒 Skrypt Zaciemniony",
        "obf_desc":       "Twój skrypt jest chroniony.\n\n🔑 Do użycia wymagane jest hasło.",
        "obf_password":   "🔑 Hasło",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Przesyłanie Zakończone",
        "ls_desc":        "Twój plik został przesłany na Rubiš.\nPoniższy loadstring wczyta go bezpośrednio — brak klucza w URL, tylko do odczytu.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Podoba ci się bot?** Głosowanie pomaga mu rosnąć i pozostać darmowym!",
        "check_dms":      "**📩 Sprawdź swoje wiadomości prywatne, aby kontynuować**",
        "copy_ls":        "Kopiuj Loadstring",
        "view_raw":       "Wyświetl Raw",
        "vote_btn":       "Głosuj na Top.gg",
        "vote_for_bot":   "⭐ Głosuj na Bota",
        "help_server":    "Serwer Pomocy",
        "credits":        "Twórcy",
        "edit_script":    "Edytuj Skrypt",
        "valid_ls":       "✅ Loadstring jest prawidłowy i dostępny!",
        "invalid_ls":     "❌ URL loadstringa jest niedostępny.",
        "edit_prompt":  "📝 **Sprawdź swoje DM — wyślij tam nowy skrypt lub plik.**",
        "edit_send_new":  "📄 **Wyślij nowy skrypt lub plik**\n• Wklej tekst **LUB** prześlij dowolny plik\n⏱️ Masz 5 minut",
        "edit_saving":  "⏳ Zapisywanie zmian…",
        "edit_success":  "✅ Scrap zaktualizowany pomyślnie! URL loadstringa pozostaje taki sam.",
        "edit_fail":  "❌ Edycja nie powiodła się. Spróbuj ponownie.",
        "not_your_scrap":  "❌ Tylko osoba, która przesłała ten plik, może go edytować lub usunąć.",
        "delete_confirm":  "🗑️ **Czy na pewno chcesz trwale usunąć ten scrap?**\nTej operacji nie można cofnąć.",
        "delete_success":  "✅ Scrap usunięty pomyślnie.",
        "delete_fail":  "❌ Usunięcie nie powiodło się. Spróbuj ponownie.",
        "delete_cancelled":  "❌ Usunięcie anulowane.",
        "edit_web_hint":  "Otwórz w edytorze Rubiš",
        "edit_bot_hint":  "Użyj przycisku ✏️ Edytuj poniżej, aby zaktualizować treść przez bota",
        "delete_label":  "Usuń Scrap",
        "delete_bot_hint":  "Użyj przycisku 🗑️ Usuń poniżej, aby trwale usunąć ten scrap",
    },

    # -- Dutch -----------------------------------------------------------------
    "nl": {
        "send_script":    "📄 **Stuur je script of bestand**\n• Plak tekst **OF** upload elk bestandstype\n⏱️ Sessie verloopt over 5 minuten",
        "send_password":  "🔐 **Stuur een wachtwoord voor dit script**",
        "protecting":     "🔐 **Script wordt beveiligd**",
        "uploading":      "⏳ Bestand uploaden…",
        "decode_fail":    "❌ Kon bestand niet lezen. Zorg ervoor dat het tekst bevat.",
        "upload_fail":    "❌ Upload mislukt. Probeer het later opnieuw.",
        "api_fail":       "❌ Beide API's zijn mislukt. Probeer het later opnieuw.",
        "protect_fail":   "❌ Er is een fout opgetreden bij het beveiligen.\nProbeer het later opnieuw.",
        "timeout":        "⏰ Sessie verlopen. Gebruik de opdracht opnieuw.",
        "active_session": "❌ Je hebt al een actieve sessie.",
        "vote_title":     "⭐ Stemmen Vereist",
        "vote_desc":      "Je moet op de bot stemmen om deze opdracht te gebruiken.\n\n🔗 Stem hier: {vote_link}\n\nNa het stemmen, voer de opdracht opnieuw uit.",
        "obf_title":      "🔒 Script Versleuteld",
        "obf_desc":       "Je script is beveiligd.\n\n🔑 Een wachtwoord is vereist om het te gebruiken.",
        "obf_password":   "🔑 Wachtwoord",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Upload Voltooid",
        "ls_desc":        "Je bestand is geüpload naar Rubiš.\nDe loadstring laadt het direct — geen sleutel in URL, alleen lezen.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Vind je de bot leuk?** Stemmen helpt hem groeien en gratis te blijven!",
        "check_dms":      "**📩 Controleer je DM's om door te gaan**",
        "copy_ls":        "Loadstring kopiëren",
        "view_raw":       "Raw bekijken",
        "vote_btn":       "Stem op Top.gg",
        "vote_for_bot":   "⭐ Stem voor de Bot",
        "help_server":    "Helpserver",
        "credits":        "Credits",
        "edit_script":    "Script bewerken",
        "valid_ls":       "✅ Loadstring is geldig en bereikbaar!",
        "invalid_ls":     "❌ De loadstring-URL is niet bereikbaar.",
        "edit_prompt":  "📝 **Controleer je DM's — stuur daar je nieuwe script of bestand.**",
        "edit_send_new":  "📄 **Stuur je nieuwe script of bestand**\n• Plak tekst **OF** upload elk bestandstype\n⏱️ Je hebt 5 minuten",
        "edit_saving":  "⏳ Wijzigingen opslaan…",
        "edit_success":  "✅ Scrap succesvol bijgewerkt! De loadstring-URL blijft hetzelfde.",
        "edit_fail":  "❌ Bewerking mislukt. Probeer opnieuw.",
        "not_your_scrap":  "❌ Alleen de persoon die dit heeft geüpload kan het bewerken of verwijderen.",
        "delete_confirm":  "🗑️ **Weet je zeker dat je deze scrap permanent wilt verwijderen?**\nDit kan niet ongedaan worden gemaakt.",
        "delete_success":  "✅ Scrap succesvol verwijderd.",
        "delete_fail":  "❌ Verwijderen mislukt. Probeer opnieuw.",
        "delete_cancelled":  "❌ Verwijdering geannuleerd.",
        "edit_web_hint":  "Openen in Rubiš-editor",
        "edit_bot_hint":  "Gebruik de ✏️ Bewerken-knop hieronder om de inhoud via de bot bij te werken",
        "delete_label":  "Scrap verwijderen",
        "delete_bot_hint":  "Gebruik de 🗑️ Verwijderen-knop hieronder om deze scrap permanent te verwijderen",
    },

    # -- Italian ---------------------------------------------------------------
    "it": {
        "send_script":    "📄 **Invia il tuo script o file**\n• Incolla testo **O** carica qualsiasi file\n⏱️ La sessione scade tra 5 minuti",
        "send_password":  "🔐 **Invia una password per questo script**",
        "protecting":     "🔐 **Protezione Script**",
        "uploading":      "⏳ Caricamento file…",
        "decode_fail":    "❌ Impossibile leggere il file. Assicurati che contenga testo.",
        "upload_fail":    "❌ Caricamento fallito. Riprova più tardi.",
        "api_fail":       "❌ Entrambe le API hanno fallito. Riprova più tardi.",
        "protect_fail":   "❌ Si è verificato un errore durante la protezione.\nRiprova più tardi.",
        "timeout":        "⏰ Sessione scaduta. Usa il comando di nuovo.",
        "active_session": "❌ Hai già una sessione attiva.",
        "vote_title":     "⭐ Voto Richiesto",
        "vote_desc":      "Devi votare per il bot per usare questo comando.\n\n🔗 Vota qui: {vote_link}\n\nDopo aver votato, esegui di nuovo il comando.",
        "obf_title":      "🔒 Script Offuscato",
        "obf_desc":       "Il tuo script è protetto.\n\n🔑 È richiesta una password per usarlo.",
        "obf_password":   "🔑 Password",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Caricamento Completato",
        "ls_desc":        "Il tuo file è stato caricato su Rubiš.\nIl loadstring qui sotto lo carica direttamente — nessuna chiave nell'URL, sola lettura.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Ti piace il bot?** Votare aiuta a farlo crescere e a mantenerlo gratuito!",
        "check_dms":      "**📩 Controlla i tuoi DM per continuare**",
        "copy_ls":        "Copia Loadstring",
        "view_raw":       "Visualizza Raw",
        "vote_btn":       "Vota su Top.gg",
        "vote_for_bot":   "⭐ Vota per il Bot",
        "help_server":    "Server di Aiuto",
        "credits":        "Crediti",
        "edit_script":    "Modifica Script",
        "valid_ls":       "✅ Loadstring valido e accessibile!",
        "invalid_ls":     "❌ L'URL del loadstring non è accessibile.",
        "edit_prompt":  "📝 **Controlla i tuoi DM — invia lì il nuovo script o file.**",
        "edit_send_new":  "📄 **Invia il nuovo script o file**\n• Incolla testo **O** carica qualsiasi file\n⏱️ Hai 5 minuti",
        "edit_saving":  "⏳ Salvataggio modifiche…",
        "edit_success":  "✅ Scrap aggiornato con successo! L'URL del loadstring rimane lo stesso.",
        "edit_fail":  "❌ Modifica fallita. Riprova.",
        "not_your_scrap":  "❌ Solo chi ha caricato questo file può modificarlo o eliminarlo.",
        "delete_confirm":  "🗑️ **Sei sicuro di voler eliminare definitivamente questo scrap?**\nQuesta azione non può essere annullata.",
        "delete_success":  "✅ Scrap eliminato con successo.",
        "delete_fail":  "❌ Eliminazione fallita. Riprova.",
        "delete_cancelled":  "❌ Eliminazione annullata.",
        "edit_web_hint":  "Apri nell'editor di Rubiš",
        "edit_bot_hint":  "Usa il pulsante ✏️ Modifica sotto per aggiornare il contenuto tramite bot",
        "delete_label":  "Elimina Scrap",
        "delete_bot_hint":  "Usa il pulsante 🗑️ Elimina sotto per rimuovere definitivamente questo scrap",
    },

    # -- Swedish ---------------------------------------------------------------
    "sv-SE": {
        "send_script":    "📄 **Skicka ditt skript eller din fil**\n• Klistra in text **ELLER** ladda upp valfri fil\n⏱️ Sessionen löper ut om 5 minuter",
        "send_password":  "🔐 **Skicka ett lösenord för detta skript**",
        "protecting":     "🔐 **Skyddar Skript**",
        "uploading":      "⏳ Laddar upp din fil…",
        "decode_fail":    "❌ Kunde inte läsa filen. Se till att den innehåller text.",
        "upload_fail":    "❌ Uppladdning misslyckades. Försök igen senare.",
        "api_fail":       "❌ Båda API:erna misslyckades. Försök igen senare.",
        "protect_fail":   "❌ Ett fel uppstod vid skydd av skriptet.\nFörsök igen senare.",
        "timeout":        "⏰ Sessionen har gått ut. Använd kommandot igen.",
        "active_session": "❌ Du har redan en aktiv session.",
        "vote_title":     "⭐ Röstning Krävs",
        "vote_desc":      "Du måste rösta på boten för att använda detta kommando.\n\n🔗 Rösta här: {vote_link}\n\nEfter röstning, kör kommandot igen.",
        "obf_title":      "🔒 Skript Fördunklat",
        "obf_desc":       "Ditt skript är skyddat.\n\n🔑 Ett lösenord krävs för att använda det.",
        "obf_password":   "🔑 Lösenord",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Uppladdning Klar",
        "ls_desc":        "Din fil har laddats upp till Rubiš.\nLoadstringen nedan laddar den direkt — ingen nyckel i URL, skrivskyddad.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Tycker du om boten?** Röstning hjälper den växa och förbli gratis!",
        "check_dms":      "**📩 Kolla dina DM för att fortsätta**",
        "copy_ls":        "Kopiera Loadstring",
        "view_raw":       "Visa Raw",
        "vote_btn":       "Rösta på Top.gg",
        "vote_for_bot":   "⭐ Rösta på Boten",
        "help_server":    "Hjälpserver",
        "credits":        "Tack till",
        "edit_script":    "Redigera Skript",
        "valid_ls":       "✅ Loadstring är giltig och nåbar!",
        "invalid_ls":     "❌ Loadstring-URL:en är inte nåbar.",
        "edit_prompt":  "📝 **Kolla dina DM — skicka ditt nya skript eller din fil dit.**",
        "edit_send_new":  "📄 **Skicka ditt nya skript eller din fil**\n• Klistra in text **ELLER** ladda upp valfri fil\n⏱️ Du har 5 minuter",
        "edit_saving":  "⏳ Sparar ändringar…",
        "edit_success":  "✅ Scrap uppdaterades! Loadstring-URL:en förblir densamma.",
        "edit_fail":  "❌ Redigering misslyckades. Försök igen.",
        "not_your_scrap":  "❌ Endast den som laddade upp detta kan redigera eller radera det.",
        "delete_confirm":  "🗑️ **Är du säker på att du vill radera denna scrap permanent?**\nDetta kan inte ångras.",
        "delete_success":  "✅ Scrap raderades.",
        "delete_fail":  "❌ Radering misslyckades. Försök igen.",
        "delete_cancelled":  "❌ Radering avbruten.",
        "edit_web_hint":  "Öppna i Rubiš-redigerare",
        "edit_bot_hint":  "Använd knappen ✏️ Redigera nedan för att uppdatera innehållet via boten",
        "delete_label":  "Radera Scrap",
        "delete_bot_hint":  "Använd knappen 🗑️ Radera nedan för att permanent ta bort denna scrap",
    },

    # -- Ukrainian -------------------------------------------------------------
    "uk": {
        "send_script":    "📄 **Надішліть ваш скрипт або файл**\n• Вставте текст **або** завантажте будь-який файл\n⏱️ Сесія закінчиться через 5 хвилин",
        "send_password":  "🔐 **Надішліть пароль для цього скрипта**",
        "protecting":     "🔐 **Захист скрипта**",
        "uploading":      "⏳ Завантаження файлу…",
        "decode_fail":    "❌ Не вдалося прочитати файл. Переконайтеся, що він містить текст.",
        "upload_fail":    "❌ Помилка завантаження. Спробуйте пізніше.",
        "api_fail":       "❌ Обидва API недоступні. Спробуйте пізніше.",
        "protect_fail":   "❌ Помилка під час захисту скрипта.\nСпробуйте пізніше.",
        "timeout":        "⏰ Сесія закінчилася. Використайте команду знову.",
        "active_session": "❌ У вас вже є активна сесія.",
        "vote_title":     "⭐ Потрібне Голосування",
        "vote_desc":      "Проголосуйте за бота, щоб використовувати цю команду.\n\n🔗 Голосувати тут: {vote_link}\n\nПісля голосування запустіть команду знову.",
        "obf_title":      "🔒 Скрипт Захищено",
        "obf_desc":       "Ваш скрипт захищено.\n\n🔑 Для використання потрібен пароль.",
        "obf_password":   "🔑 Пароль",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Завантаження Завершено",
        "ls_desc":        "Ваш файл завантажено на Rubiš.\nLoadstring нижче завантажить його напряму — без ключа в URL, тільки читання.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Подобається бот?** Голосування допомагає йому рости і залишатися безкоштовним!",
        "check_dms":      "**📩 Перевірте особисті повідомлення для продовження**",
        "copy_ls":        "Скопіювати Loadstring",
        "view_raw":       "Переглянути Raw",
        "vote_btn":       "Голосувати на Top.gg",
        "vote_for_bot":   "⭐ Голосувати за бота",
        "help_server":    "Сервер допомоги",
        "credits":        "Автори",
        "edit_script":    "Редагувати скрипт",
        "valid_ls":       "✅ Loadstring дійсний і доступний!",
        "invalid_ls":     "❌ URL loadstring недоступний.",
        "edit_prompt":  "📝 **Перевірте особисті повідомлення — надішліть туди новий скрипт або файл.**",
        "edit_send_new":  "📄 **Надішліть новий скрипт або файл**\n• Вставте текст **або** завантажте будь-який файл\n⏱️ У вас є 5 хвилин",
        "edit_saving":  "⏳ Збереження змін…",
        "edit_success":  "✅ Скрипт оновлено! URL loadstring залишається незмінним.",
        "edit_fail":  "❌ Помилка редагування. Спробуйте знову.",
        "not_your_scrap":  "❌ Лише той, хто завантажив, може редагувати або видалити.",
        "delete_confirm":  "🗑️ **Ви впевнені, що хочете безповоротно видалити цей скрипт?**\nЦе не можна скасувати.",
        "delete_success":  "✅ Скрипт успішно видалено.",
        "delete_fail":  "❌ Помилка видалення. Спробуйте знову.",
        "delete_cancelled":  "❌ Видалення скасовано.",
        "edit_web_hint":  "Відкрити в редакторі Rubiš",
        "edit_bot_hint":  "Натисніть кнопку ✏️ Редагувати нижче, щоб оновити вміст через бота",
        "delete_label":  "Видалити скрипт",
        "delete_bot_hint":  "Натисніть кнопку 🗑️ Видалити нижче для безповоротного видалення",
    },

    # -- Thai ------------------------------------------------------------------
    "th": {
        "send_script":    "📄 **ส่งสคริปต์หรือไฟล์ของคุณ**\n• วางข้อความ **หรือ** อัปโหลดไฟล์ใดก็ได้\n⏱️ เซสชันจะหมดอายุใน 5 นาที",
        "send_password":  "🔐 **ส่งรหัสผ่านสำหรับสคริปต์นี้**",
        "protecting":     "🔐 **กำลังป้องกันสคริปต์**",
        "uploading":      "⏳ กำลังอัปโหลดไฟล์…",
        "decode_fail":    "❌ ไม่สามารถอ่านไฟล์ได้ โปรดตรวจสอบว่ามีข้อความอยู่",
        "upload_fail":    "❌ อัปโหลดล้มเหลว โปรดลองอีกครั้งในภายหลัง",
        "api_fail":       "❌ API ทั้งสองล้มเหลว โปรดลองอีกครั้งในภายหลัง",
        "protect_fail":   "❌ เกิดข้อผิดพลาดขณะป้องกันสคริปต์\nโปรดลองอีกครั้งในภายหลัง",
        "timeout":        "⏰ เซสชันหมดอายุ โปรดใช้คำสั่งอีกครั้ง",
        "active_session": "❌ คุณมีเซสชันที่ใช้งานอยู่แล้ว",
        "vote_title":     "⭐ ต้องการการโหวต",
        "vote_desc":      "คุณต้องโหวตให้บอทเพื่อใช้คำสั่งนี้\n\n🔗 โหวตที่นี่: {vote_link}\n\nหลังโหวตแล้ว ให้รันคำสั่งอีกครั้ง",
        "obf_title":      "🔒 สคริปต์ถูกปกป้องแล้ว",
        "obf_desc":       "สคริปต์ของคุณได้รับการป้องกันแล้ว\n\n🔑 ต้องใช้รหัสผ่านเพื่อใช้งาน",
        "obf_password":   "🔑 รหัสผ่าน",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ อัปโหลดสำเร็จ",
        "ls_desc":        "ไฟล์ของคุณถูกอัปโหลดไปยัง Rubiš แล้ว\nloadstring ด้านล่างจะโหลดมันโดยตรง — ไม่มีคีย์ใน URL อ่านอย่างเดียว",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **ชอบบอทนี้ไหม?** การโหวตช่วยให้มันเติบโตและฟรีต่อไป!",
        "check_dms":      "**📩 ตรวจสอบ DM ของคุณเพื่อดำเนินการต่อ**",
        "copy_ls":        "คัดลอก Loadstring",
        "view_raw":       "ดู Raw",
        "vote_btn":       "โหวตบน Top.gg",
        "vote_for_bot":   "⭐ โหวตให้บอท",
        "help_server":    "เซิร์ฟเวอร์ช่วยเหลือ",
        "credits":        "เครดิต",
        "edit_script":    "แก้ไขสคริปต์",
        "valid_ls":       "✅ Loadstring ถูกต้องและสามารถเข้าถึงได้!",
        "invalid_ls":     "❌ URL ของ loadstring ไม่สามารถเข้าถึงได้",
        "edit_prompt":  "📝 **ตรวจสอบ DM ของคุณ — ส่งสคริปต์หรือไฟล์ใหม่ที่นั่น**",
        "edit_send_new":  "📄 **ส่งสคริปต์หรือไฟล์ใหม่ของคุณ**\n• วางข้อความ **หรือ** อัปโหลดไฟล์ใดก็ได้\n⏱️ คุณมี 5 นาที",
        "edit_saving":  "⏳ กำลังบันทึกการเปลี่ยนแปลง…",
        "edit_success":  "✅ อัปเดต Scrap สำเร็จ! URL loadstring ยังคงเดิม",
        "edit_fail":  "❌ การแก้ไขล้มเหลว โปรดลองอีกครั้ง",
        "not_your_scrap":  "❌ เฉพาะผู้ที่อัปโหลดเท่านั้นที่สามารถแก้ไขหรือลบได้",
        "delete_confirm":  "🗑️ **แน่ใจหรือไม่ว่าต้องการลบ scrap นี้อย่างถาวร?**\nไม่สามารถยกเลิกได้",
        "delete_success":  "✅ ลบ Scrap สำเร็จ",
        "delete_fail":  "❌ การลบล้มเหลว โปรดลองอีกครั้ง",
        "delete_cancelled":  "❌ ยกเลิกการลบแล้ว",
        "edit_web_hint":  "เปิดในตัวแก้ไข Rubiš",
        "edit_bot_hint":  "ใช้ปุ่ม ✏️ แก้ไข ด้านล่างเพื่ออัปเดตเนื้อหาผ่านบอท",
        "delete_label":  "ลบ Scrap",
        "delete_bot_hint":  "ใช้ปุ่ม 🗑️ ลบ ด้านล่างเพื่อลบ scrap นี้อย่างถาวร",
    },

    # -- Vietnamese ------------------------------------------------------------
    "vi": {
        "send_script":    "📄 **Gửi script hoặc tệp của bạn**\n• Dán văn bản **HOẶC** tải lên bất kỳ tệp nào\n⏱️ Phiên làm việc hết hạn sau 5 phút",
        "send_password":  "🔐 **Gửi mật khẩu cho script này**",
        "protecting":     "🔐 **Đang bảo vệ Script**",
        "uploading":      "⏳ Đang tải tệp lên…",
        "decode_fail":    "❌ Không thể đọc tệp. Hãy chắc chắn rằng nó chứa văn bản.",
        "upload_fail":    "❌ Tải lên thất bại. Vui lòng thử lại sau.",
        "api_fail":       "❌ Cả hai API đều thất bại. Vui lòng thử lại sau.",
        "protect_fail":   "❌ Đã xảy ra lỗi khi bảo vệ script.\nVui lòng thử lại sau.",
        "timeout":        "⏰ Phiên làm việc đã hết hạn. Vui lòng chạy lại lệnh.",
        "active_session": "❌ Bạn đã có một phiên làm việc đang hoạt động.",
        "vote_title":     "⭐ Cần Bình Chọn",
        "vote_desc":      "Bạn cần bình chọn cho bot để sử dụng lệnh này.\n\n🔗 Bình chọn tại đây: {vote_link}\n\nSau khi bình chọn, hãy chạy lại lệnh.",
        "obf_title":      "🔒 Script Đã Được Bảo Vệ",
        "obf_desc":       "Script của bạn đã được bảo vệ.\n\n🔑 Cần mật khẩu để sử dụng.",
        "obf_password":   "🔑 Mật khẩu",
        "obf_ls_label":   "📎 Loadstring",
        "ls_title":       "✅ Tải Lên Hoàn Tất",
        "ls_desc":        "Tệp của bạn đã được tải lên Rubiš.\nLoadstring bên dưới sẽ tải nó trực tiếp — không có khóa trong URL, chỉ đọc.",
        "ls_label":       "📜 Loadstring",
        "enjoy_vote":     "⭐ **Thích bot không?** Bình chọn giúp nó phát triển và miễn phí!",
        "check_dms":      "**📩 Kiểm tra DM của bạn để tiếp tục**",
        "copy_ls":        "Sao chép Loadstring",
        "view_raw":       "Xem Raw",
        "vote_btn":       "Bình chọn trên Top.gg",
        "vote_for_bot":   "⭐ Bình Chọn cho Bot",
        "help_server":    "Server Hỗ Trợ",
        "credits":        "Tín dụng",
        "edit_script":    "Chỉnh sửa Script",
        "valid_ls":       "✅ Loadstring hợp lệ và có thể truy cập!",
        "invalid_ls":     "❌ URL loadstring không thể truy cập.",
        "edit_prompt":  "📝 **Kiểm tra DM của bạn — gửi script hoặc tệp mới tại đó.**",
        "edit_send_new":  "📄 **Gửi script hoặc tệp mới của bạn**\n• Dán văn bản **HOẶC** tải lên bất kỳ tệp nào\n⏱️ Bạn có 5 phút",
        "edit_saving":  "⏳ Đang lưu thay đổi…",
        "edit_success":  "✅ Cập nhật Scrap thành công! URL loadstring vẫn giữ nguyên.",
        "edit_fail":  "❌ Chỉnh sửa thất bại. Vui lòng thử lại.",
        "not_your_scrap":  "❌ Chỉ người đã tải lên mới có thể chỉnh sửa hoặc xóa.",
        "delete_confirm":  "🗑️ **Bạn có chắc muốn xóa vĩnh viễn scrap này không?**\nKhông thể hoàn tác.",
        "delete_success":  "✅ Xóa Scrap thành công.",
        "delete_fail":  "❌ Xóa thất bại. Vui lòng thử lại.",
        "delete_cancelled":  "❌ Đã hủy xóa.",
        "edit_web_hint":  "Mở trong trình soạn thảo Rubiš",
        "edit_bot_hint":  "Dùng nút ✏️ Chỉnh sửa bên dưới để cập nhật nội dung qua bot",
        "delete_label":  "Xóa Scrap",
        "delete_bot_hint":  "Dùng nút 🗑️ Xóa bên dưới để xóa vĩnh viễn scrap này",
    },
}
# -- translation helper --------------------------------------------------------
def t(locale, key: str, **kwargs) -> str:
    lang = str(locale) if locale else "en-US"
    strings = STRINGS.get(lang) or STRINGS.get(lang.split("-")[0]) or STRINGS["en-US"]
    text = strings.get(key) or STRINGS["en-US"].get(key, key)
    return text.format(**kwargs) if kwargs else text


# =============================================================================
#  INPUT LIMITS  --  must match the server's own checks (index.js:
#  PASSWORD_MIN/MAX, CUSTOM_PATH_MIN/MAX, validatePassword, validateCustomPath)
#  so a bad password or path is caught here instead of burning a round trip
#  to /api/create just to get rejected.
# =============================================================================
PASSWORD_MIN, PASSWORD_MAX         = 5, 20
CUSTOM_PATH_MIN, CUSTOM_PATH_MAX   = 3, 20
_CUSTOM_PATH_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9_-]*[A-Za-z0-9])?$")

def validate_password(pw: str) -> str | None:
    """Returns an error string, or None if pw is acceptable."""
    pw = pw or ""
    if not (PASSWORD_MIN <= len(pw.strip()) <= PASSWORD_MAX) or len(pw) > PASSWORD_MAX:
        return f"Password must be {PASSWORD_MIN}-{PASSWORD_MAX} characters."
    return None

def validate_custom_path(raw: str) -> tuple[bool, str]:
    """Returns (True, normalized_name) or (False, error_message)."""
    if any(ch.isspace() for ch in raw):
        return False, "Custom path cannot contain spaces or line breaks."
    if not (CUSTOM_PATH_MIN <= len(raw) <= CUSTOM_PATH_MAX):
        return False, f"Custom path must be {CUSTOM_PATH_MIN}-{CUSTOM_PATH_MAX} characters."
    if not _CUSTOM_PATH_RE.match(raw):
        return False, "Use only letters, numbers, - and _ (must start and end with a letter or number)."
    return True, raw.lower()

# =============================================================================
#  RUBIS API  --  Swagger: https://api.rubis.app/v2/swagger.json
#  POST /scrap          -> creates scrap, returns JSON with scrapID, raw, ownerKey
#  GET  /scrap/{id}/raw -> raw content (no key required for public scraps)
#  No accessKey set     -> public scrap, raw URL needs no token
#  ownerKey returned    -> stored nowhere on our end (user cannot edit via bot)
# =============================================================================
async def upload_to_rubis(content: str) -> dict | None:
    """
    POST https://api.rubis.app/v2/scrap?public=true
    Body : text/plain  (the raw script content, UTF-8)

    Returns a dict with keys:
        raw_url   - public raw content URL  (no auth needed)
        view_url  - browser view URL
        scrap_id  - scrap ID (needed for edit/delete)
        owner_key - owner key  (needed for edit/delete -- keep private!)
    Returns None on failure.

    IMPORTANT -- Swagger spec:
      * public=true  -> scrap is public, GET /raw needs NO accessKey
      * Without public=true -> raw returns {"success":false,"message":"Unauthorised"}
      * PUT  /scrap/{id}?ownerKey=...  -> replace content (edit)
      * DELETE /scrap/{id}?ownerKey=... -> delete scrap
    """
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(
                "https://api.rubis.app/v2/scrap",
                params={"public": "true"},
                data=content.encode("utf-8"),
                headers={"Content-Type": "text/plain"},
                timeout=aiohttp.ClientTimeout(total=20),
            ) as r:
                body = await r.text()
                print(f"[Rubis] status={r.status} body={body[:300]}")
                if r.status in (200, 201):
                    import json as _j
                    data = _j.loads(body)
                    if data.get("success"):
                        raw_url   = data.get("raw")
                        view_url  = data.get("view") or ""
                        scrap_id  = data.get("scrapID") or data.get("id") or ""
                        owner_key = data.get("ownerKey") or ""
                        if raw_url:
                            return {
                                "raw_url":   raw_url,
                                "view_url":  view_url,
                                "scrap_id":  scrap_id,
                                "owner_key": owner_key,
                            }
        except Exception as e:
            print(f"[Rubis] Upload error: {e}")
    return None


async def edit_rubis_scrap(scrap_id: str, owner_key: str, new_content: str) -> bool:
    """PUT /scrap/{id}?ownerKey=... -- replace scrap content."""
    async with aiohttp.ClientSession() as session:
        try:
            async with session.put(
                f"https://api.rubis.app/v2/scrap/{scrap_id}",
                params={"ownerKey": owner_key},
                data=new_content.encode("utf-8"),
                headers={"Content-Type": "text/plain"},
                timeout=aiohttp.ClientTimeout(total=20),
            ) as r:
                print(f"[Rubis] edit status={r.status}")
                return r.status in (200, 201, 204)
        except Exception as e:
            print(f"[Rubis] Edit error: {e}")
    return False


async def delete_rubis_scrap(scrap_id: str, owner_key: str) -> bool:
    """DELETE /scrap/{id}?ownerKey=... -- permanently delete scrap."""
    async with aiohttp.ClientSession() as session:
        try:
            async with session.delete(
                f"https://api.rubis.app/v2/scrap/{scrap_id}",
                params={"ownerKey": owner_key},
                timeout=aiohttp.ClientTimeout(total=20),
            ) as r:
                print(f"[Rubis] delete status={r.status}")
                return r.status in (200, 201, 204)
        except Exception as e:
            print(f"[Rubis] Delete error: {e}")
    return False



# =============================================================================
#  FILE DECODE
# =============================================================================
def decode_bytes(raw: bytes) -> str | None:
    for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252", "utf-16"):
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return None


# =============================================================================
#  WEBSITE API  (discordbot.js on the site) — /connect, /panel, /myscripts,
#  and the public verify-key embed all go through these two helpers.
#  Every call is authenticated with the shared x-bot-secret header; the site
#  never trusts a bare discordId without it. Returns the parsed JSON dict on
#  success, or None if the request failed outright (network error, site
#  down, etc.) — callers should treat None the same as a generic failure.
# =============================================================================
async def api_get(path: str, params: dict | None = None) -> dict | None:
    if not WEB_BASE_URL or not BOT_API_SECRET:
        return None
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(
                WEB_BASE_URL + path,
                params=params or {},
                headers={"x-bot-secret": BOT_API_SECRET},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as r:
                return await r.json()
    except Exception as e:
        print(f"[API GET {path}] {e}")
        return None


async def api_post(path: str, json_body: dict | None = None) -> dict | None:
    if not WEB_BASE_URL or not BOT_API_SECRET:
        return None
    try:
        async with aiohttp.ClientSession() as s:
            async with s.post(
                WEB_BASE_URL + path,
                json=json_body or {},
                headers={"x-bot-secret": BOT_API_SECRET},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as r:
                return await r.json()
    except Exception as e:
        print(f"[API POST {path}] {e}")
        return None


# =============================================================================
#  DISCORD VIEWS
# =============================================================================
class DMView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(label="Open DMs", style=discord.ButtonStyle.link, url=DM_LINK))


class ObfResultView(discord.ui.View):
    def __init__(self, loadstring: str, edit_url: str, locale):
        super().__init__(timeout=None)
        self._ls = loadstring
        self.add_item(discord.ui.Button(label=t(locale, "edit_script"), style=discord.ButtonStyle.link, url=edit_url))
        self.add_item(discord.ui.Button(label=t(locale, "help_server"), style=discord.ButtonStyle.link, url="https://discord.gg/zqH627Sp4T"))
        self.add_item(discord.ui.Button(label=t(locale, "credits"),     style=discord.ButtonStyle.link, url="https://guns.lol/shantipriyapal"))

    @discord.ui.button(label="Copy Loadstring", style=discord.ButtonStyle.primary, row=1)
    async def copy(self, i: discord.Interaction, _b): await i.response.send_message(self._ls, ephemeral=True)


class LSResultView(discord.ui.View):
    """
    Loadstring result view — full management panel.
    Row 0 (link buttons):
        • View Raw    → GET /scrap/{id}/raw  (public, no auth)
        • Help Server
    Row 1 (action buttons):
        • Copy Loadstring  — ephemeral copy
        • ✅ Validate      — HEAD check the raw URL
        *  Edit          -- PUT /scrap/{id}?ownerKey=...  (DM flow)
        *  Delete        -- DELETE /scrap/{id}?ownerKey=... (confirm first)

    ownerKey is stored only in memory for this view's lifetime (timeout=600s).
    It is NEVER sent to a public channel — all interactions are ephemeral or DM.
    """
    def __init__(self, loadstring: str, raw_url: str, scrap_id: str,
                 owner_key: str, locale, user_id: int):
        super().__init__(timeout=600)
        self._ls        = loadstring
        self._raw_url   = raw_url
        self._scrap_id  = scrap_id
        self._owner_key = owner_key
        self._locale    = locale
        self._user_id   = user_id
        # Row 0 -- link buttons
        self.add_item(discord.ui.Button(
            label=t(locale, "view_raw"),
            style=discord.ButtonStyle.link,
            url=raw_url, row=0))
        self.add_item(discord.ui.Button(
            label=t(locale, "help_server"),
            style=discord.ButtonStyle.link,
            url="https://discord.gg/zqH627Sp4T", row=0))

    # -- Copy -----------------------------------------------------------------
    @discord.ui.button(label="Copy Loadstring", style=discord.ButtonStyle.primary, row=1)
    async def copy(self, i: discord.Interaction, _b):
        await i.response.send_message(self._ls, ephemeral=True)


    # -- Edit -----------------------------------------------------------------
    @discord.ui.button(label="Edit", style=discord.ButtonStyle.secondary, row=2)
    async def edit(self, i: discord.Interaction, _b):
        # Only the original uploader can edit
        if i.user.id != self._user_id:
            await i.response.send_message(
                t(self._locale, "not_your_scrap"), ephemeral=True)
            return

        await i.response.send_message(
            t(self._locale, "edit_prompt"), ephemeral=True)

        dm = await i.user.create_dm()
        await dm.send(t(self._locale, "edit_send_new"))

        def check(m):
            return m.author.id == self._user_id and m.channel == dm

        try:
            msg = await bot.wait_for("message", check=check, timeout=300)

            # Read new content from attachment or text
            if msg.attachments:
                raw = await msg.attachments[0].read()
                new_content = decode_bytes(raw) or raw.decode("latin-1")
            else:
                new_content = msg.content.strip()

            await dm.send(t(self._locale, "edit_saving"))
            ok = await edit_rubis_scrap(self._scrap_id, self._owner_key, new_content)

            if ok:
                await dm.send(t(self._locale, "edit_success"))
            else:
                await dm.send(t(self._locale, "edit_fail"))

        except asyncio.TimeoutError:
            await dm.send(t(self._locale, "timeout"))

    # -- Delete ---------------------------------------------------------------
    @discord.ui.button(label="Delete", style=discord.ButtonStyle.danger, row=2)
    async def delete(self, i: discord.Interaction, _b):
        if i.user.id != self._user_id:
            await i.response.send_message(
                t(self._locale, "not_your_scrap"), ephemeral=True)
            return

        # Ask for confirmation first
        await i.response.send_message(
            t(self._locale, "delete_confirm"),
            view=_DeleteConfirmView(self._scrap_id, self._owner_key,
                                    self._locale, self._user_id),
            ephemeral=True)


class _DeleteConfirmView(discord.ui.View):
    """Ephemeral Yes/No confirmation before permanently deleting a scrap."""
    def __init__(self, scrap_id: str, owner_key: str, locale, user_id: int):
        super().__init__(timeout=60)
        self._scrap_id  = scrap_id
        self._owner_key = owner_key
        self._locale    = locale
        self._user_id   = user_id

    @discord.ui.button(label="Yes, delete it", style=discord.ButtonStyle.danger)
    async def confirm(self, i: discord.Interaction, _b):
        if i.user.id != self._user_id:
            await i.response.send_message(t(self._locale, "not_your_scrap"), ephemeral=True)
            return
        await i.response.defer(ephemeral=True)
        ok = await delete_rubis_scrap(self._scrap_id, self._owner_key)
        msg = t(self._locale, "delete_success") if ok else t(self._locale, "delete_fail")
        await i.followup.send(msg, ephemeral=True)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, i: discord.Interaction, _b):
        await i.response.send_message(t(self._locale, "delete_cancelled"), ephemeral=True)
        self.stop()


# =============================================================================
#  VOTE CHECK
# =============================================================================
async def has_voted(user_id: int) -> bool:
    async with aiohttp.ClientSession() as s:
        async with s.get(
            f"https://top.gg/api/bots/{BOT_ID}/check?userId={user_id}",
            headers={"Authorization": TOPGG_TOKEN},
        ) as r:
            return r.status == 200 and (await r.json()).get("voted") == 1


# =============================================================================
#  COMMANDS
# =============================================================================
@bot.tree.command(name="obfuscator", description="Protect your Roblox scripts")
@app_commands.describe(custom_path=f"Optional custom link name ({CUSTOM_PATH_MIN}-{CUSTOM_PATH_MAX} chars, letters/numbers/-/_)")
async def obfuscator(interaction: discord.Interaction, custom_path: str = None):
    locale = interaction.locale

    custom_path_clean = None
    if custom_path:
        ok, result = validate_custom_path(custom_path.strip())
        if not ok:
            await interaction.response.send_message(f"\u274c {result}", ephemeral=True)
            return
        custom_path_clean = result

    # -- Defer FIRST (within Discord's 3-second window) then do async work --
    # Without this, has_voted() or create_dm() can take >3s and Discord
    # kills the interaction with error 10062 "Unknown interaction".
    await interaction.response.defer(ephemeral=True)

    voted = await has_voted(interaction.user.id)
    if not voted:
        e = discord.Embed(title=t(locale,"vote_title"), description=t(locale,"vote_desc",vote_link=VOTE_LINK), color=0xffcc00)
        v = discord.ui.View(); v.add_item(discord.ui.Button(label=t(locale,"vote_btn"), url=VOTE_LINK))
        await interaction.followup.send(embed=e, view=v, ephemeral=True); return

    if interaction.user.id in active_users:
        await interaction.followup.send(t(locale,"active_session"), ephemeral=True); return

    active_users.add(interaction.user.id)
    await interaction.followup.send(t(locale,"check_dms"), view=DMView())
    dm = await interaction.user.create_dm()
    await dm.send(t(locale,"send_script"))
    check = lambda m: m.author == interaction.user and m.channel == dm

    try:
        msg = await bot.wait_for("message", check=check, timeout=300)
        if msg.attachments:
            script = decode_bytes(await msg.attachments[0].read())
            if script is None:
                await dm.send(t(locale,"decode_fail")); return
        else:
            script = msg.content.strip()

        password = None
        for _pw_attempt in range(3):
            await dm.send(t(locale,"send_password"))
            pwd_msg = await bot.wait_for("message", check=check, timeout=120)
            candidate = pwd_msg.content.strip()
            pw_err = validate_password(candidate)
            if not pw_err:
                password = candidate
                break
            await dm.send(f"\u274c {pw_err} Try again." if _pw_attempt < 2 else f"\u274c {pw_err}")
        if password is None:
            return

        loading_msg = await dm.send(f"{t(locale,'protecting')}\n`░░░░░░░░░░ 0%`")
        for bar in ["`██░░░░░░░░ 20%`","`████░░░░░░ 40%`","`██████░░░░ 60%`","`████████░░ 80%`"]:
            await asyncio.sleep(1)
            await loading_msg.edit(content=f"{t(locale,'protecting')}\n{bar}")

        try:
            success = loadstring = edit_url = None
            api_error = None
            body = {"code": script, "password": password}
            if custom_path_clean:
                body["customPath"] = custom_path_clean

            async with aiohttp.ClientSession() as session:
                for attempt in range(3):
                    try:
                        async with session.post(
                            WEB_API_CREATE,
                            json=body,
                            headers={"x-api-key": API_KEY},
                            timeout=aiohttp.ClientTimeout(total=15)
                        ) as r:
                            if r.status == 200:
                                d = await r.json()
                                loadstring = d.get("loadstring")
                                edit_url   = d.get("edit")
                                success    = True
                                break
                            if r.status == 401:
                                # API key rejected — no point retrying
                                await loading_msg.edit(content="❌ API key invalid. Contact bot owner.")
                                return
                            if 400 <= r.status < 500:
                                # Client error (bad password/path/taken name, etc.) — the
                                # server won't change its mind on a retry, so stop now
                                # and show the real reason instead of looping blind.
                                try:
                                    d = await r.json()
                                    api_error = d.get("error")
                                except Exception:
                                    pass
                                break
                            # 5xx / unexpected status — worth one more try below
                    except Exception as e:
                        print(f"[WEB_API] attempt {attempt+1} failed: {e}")
                    if attempt < 2:
                        await asyncio.sleep(2)

            if not success:
                await loading_msg.edit(content=f"\u274c {api_error}" if api_error else t(locale, "api_fail"))
                return

            await asyncio.sleep(1)
            await loading_msg.edit(content=f"{t(locale,'protecting')}\n`██████████ 100%`")
        except Exception:
            await loading_msg.edit(content=t(locale,"protect_fail")); return

        e = discord.Embed(title=t(locale,"obf_title"), description=t(locale,"obf_desc"), color=0x00ffcc)
        e.add_field(name=t(locale,"obf_password"), value=password,       inline=False)
        e.add_field(name=t(locale,"obf_ls_label"), value="↓ Use button", inline=False)
        await dm.send(embed=e, view=ObfResultView(loadstring, edit_url, locale))
        vv=discord.ui.View(); vv.add_item(discord.ui.Button(label=t(locale,"vote_for_bot"),url=VOTE_LINK))
        await dm.send(t(locale,"enjoy_vote"), view=vv)

    except asyncio.TimeoutError:
        await dm.send(t(locale,"timeout"))
    finally:
        active_users.discard(interaction.user.id)


@bot.tree.command(name="loadstring", description="Upload any file → permanent Rubiš loadstring (no key in URL)")
async def loadstring_cmd(interaction: discord.Interaction):
    locale = interaction.locale

    # -- Defer FIRST (within Discord's 3-second window) --
    await interaction.response.defer(ephemeral=True)

    voted = await has_voted(interaction.user.id)
    if not voted:
        e = discord.Embed(title=t(locale,"vote_title"), description=t(locale,"vote_desc",vote_link=VOTE_LINK), color=0xffcc00)
        v = discord.ui.View(); v.add_item(discord.ui.Button(label=t(locale,"vote_btn"), url=VOTE_LINK))
        await interaction.followup.send(embed=e, view=v, ephemeral=True); return

    if interaction.user.id in active_users:
        await interaction.followup.send(t(locale,"active_session"), ephemeral=True); return

    active_users.add(interaction.user.id)
    await interaction.followup.send(t(locale,"check_dms"), view=DMView())
    dm = await interaction.user.create_dm()
    await dm.send(t(locale,"send_script"))
    check = lambda m: m.author == interaction.user and m.channel == dm

    try:
        msg = await bot.wait_for("message", check=check, timeout=300)
        if msg.attachments:
            raw = await msg.attachments[0].read()
            content = decode_bytes(raw) or raw.decode("latin-1")
        else:
            content = msg.content.strip()

        await dm.send(t(locale,"uploading"))

        # -- POST /scrap?public=true -> returns raw_url, view_url, scrap_id, owner_key --
        result = await upload_to_rubis(content)
        if not result:
            await dm.send(t(locale,"upload_fail")); return

        raw_url   = result["raw_url"]
        view_url  = result["view_url"]
        scrap_id  = result["scrap_id"]
        owner_key = result["owner_key"]
        loadstring = f'loadstring(game:HttpGet("{raw_url}"))()'

        # Build edit URL (Rubis web editor) and delete URL
        # Edit  -> PUT  /scrap/{id}  (requires ownerKey -- done via bot ?? button)
        # Delete-> DELETE /scrap/{id} (requires ownerKey -- done via bot ?? button)
        # The web view URL is the closest thing to a browser "edit" link
        edit_web_url = view_url if view_url else f"https://rubis.app/view/?scrap={scrap_id}"

        e = discord.Embed(
            title=t(locale, "ls_title"),
            description=t(locale, "ls_desc"),
            color=0x00ffcc
        )
        # -- Loadstring field -------------------------------------------------
        e.add_field(
            name=t(locale, "ls_label"),
            value=f"```\n{loadstring}\n```",
            inline=False
        )
        # -- Links directly in embed so user sees them at a glance ------------
        e.add_field(
            name="🔗 " + t(locale, "view_raw"),
            value=f"[{raw_url}]({raw_url})",
            inline=False
        )
        e.add_field(
            name="✏️ " + t(locale, "edit_script"),
            value=(
                f"[{t(locale, 'edit_web_hint')}]({edit_web_url})\n"
                f"_{t(locale, 'edit_bot_hint')}_"
            ),
            inline=False
        )
        e.add_field(
            name="🗑️ " + t(locale, "delete_label"),
            value=f"_{t(locale, 'delete_bot_hint')}_",
            inline=False
        )
        e.set_footer(text=f"Rubis  scrap ID: {scrap_id}")
        await dm.send(embed=e, view=LSResultView(
            loadstring, raw_url, scrap_id, owner_key, locale, interaction.user.id
        ))

        vv=discord.ui.View(); vv.add_item(discord.ui.Button(label=t(locale,"vote_for_bot"),url=VOTE_LINK))
        await dm.send(t(locale,"enjoy_vote"), view=vv)

    except asyncio.TimeoutError:
        await dm.send(t(locale,"timeout"))
    finally:
        active_users.discard(interaction.user.id)


@bot.tree.command(name="ping", description="Get bot latency")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(embed=discord.Embed(
        title="🏓 Pong!",
        description=f"> 🚀 Latency: `{round(bot.latency*1000)}ms`\n> 🛰️ API Latency: `{round(bot.latency*1000)}ms`",
        color=0x00ffcc))


@bot.tree.command(name="help", description="Bot info and command list")
async def help_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(embed=discord.Embed(
        title="Script Obfuscator",
        description=(
            "Made by **@shantipriyapal** to protect scripts from stealers and skidders.\n\n"
            "**Commands:**\n"
            "• `/obfuscator` — Protect your script with a password\n"
            "• `/loadstring` — Upload any file → permanent Rubiš loadstring\n"
            "• `/ping` — Check bot latency\n"
            "• `/vote` — Vote for the bot on Top.gg\n\n"
            "**Website account:**\n"
            "• `/connect` — Link your Discord to your ObfuscatorHub account\n"
            "• `/disconnect` — Unlink it\n"
            "• `/myscripts` — List your protected scripts\n"
            "• `/panel` — Manage a script's key system, keys, HWID resets, and set up a buyer-verification embed"
        ), color=0x00ffcc))


@bot.tree.command(name="vote", description="Vote for the bot on Top.gg")
async def vote(interaction: discord.Interaction):
    e = discord.Embed(title="⭐ Support the Bot",
        description=f"Voting helps the bot grow and keeps it free!\n\n🔗 Vote here:\n{VOTE_LINK}\n\nYou can vote every **12 hours**.",
        color=0xffcc00)
    v = discord.ui.View(); v.add_item(discord.ui.Button(label="Vote on Top.gg", url=VOTE_LINK))
    await interaction.response.send_message(embed=e, view=v)


# =============================================================================
#  WEBSITE INTEGRATION — /connect, /disconnect, /myscripts, /panel
#
#  Auth model: a Discord account is linked to a website account by running
#  /connect with a one-time code generated on the dashboard (Settings →
#  Discord Bot). Every command below just sends str(interaction.user.id) as
#  discordId to the site, which resolves it to the linked userId server-side
#  — the bot itself holds no credentials beyond the shared x-bot-secret.
# =============================================================================

STATUS_DOT = {"active": "🟢", "expired": "🔴", "revoked": "🟡", "unused": "⚪"}


@bot.tree.command(name="connect", description="Link your Discord account to your ObfuscatorHub website account")
@app_commands.describe(code="The 6-character code from your dashboard (Settings → Discord Bot)")
async def connect_cmd(interaction: discord.Interaction, code: str):
    await interaction.response.defer(ephemeral=True)
    result = await api_post("/api/discord-bot/redeem-code", {
        "code": code.strip().upper(),
        "discordId": str(interaction.user.id),
        "discordUsername": str(interaction.user),
    })
    if result and result.get("ok"):
        await interaction.followup.send("✅ Connected! Your Discord account is now linked to your ObfuscatorHub account.", ephemeral=True)
    else:
        err = (result or {}).get("error", "Failed to connect — the site may be unreachable.")
        await interaction.followup.send(f"❌ {err}", ephemeral=True)


@bot.tree.command(name="disconnect", description="Unlink your Discord account from your ObfuscatorHub website account")
async def disconnect_cmd(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    result = await api_post("/api/discord-bot/unlink-by-discord", {"discordId": str(interaction.user.id)})
    if result and result.get("ok"):
        msg = "✅ Disconnected." if result.get("wasLinked") else "You weren't connected to begin with."
        await interaction.followup.send(msg, ephemeral=True)
    else:
        await interaction.followup.send("❌ Failed to disconnect — try again later.", ephemeral=True)


@bot.tree.command(name="myscripts", description="List your protected scripts")
async def myscripts_cmd(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    result = await api_get("/api/discord-bot/scripts", {"discordId": str(interaction.user.id)})
    if not result or not result.get("ok"):
        err = (result or {}).get("error")
        msg = "❌ You haven't connected your account yet — run `/connect` first." if err == "not_linked" else "❌ Couldn't load your scripts right now."
        await interaction.followup.send(msg, ephemeral=True)
        return
    scripts = result.get("scripts", [])
    if not scripts:
        await interaction.followup.send("You don't have any protected scripts yet — create one on the website first.", ephemeral=True)
        return
    lines = [f"• `{s['id']}` — {'🔑 Key system ON' if s['keySystemEnabled'] else 'Key system off'}" for s in scripts[:25]]
    e = discord.Embed(title="Your Scripts", description="\n".join(lines), color=0x00ffcc)
    await interaction.followup.send(embed=e, ephemeral=True)


# ── Owner admin panel ─────────────────────────────────────────────────────────

async def send_owner_panel(interaction: discord.Interaction, script_id: str, *, as_edit: bool):
    ks_result = await api_get(f"/api/discord-bot/scripts/{script_id}/keysystem", {"discordId": str(interaction.user.id)})
    if not ks_result or not ks_result.get("ok"):
        msg = "❌ Couldn't load that script's key system settings."
        if as_edit: await interaction.response.edit_message(content=msg, embed=None, view=None)
        else: await interaction.followup.send(msg, ephemeral=True)
        return

    ks = ks_result.get("keySystem", {}) or {}
    enabled = bool(ks.get("enabled"))
    e = discord.Embed(title=f"Script Panel — {script_id}", color=0x00ffcc if enabled else 0x555566)
    e.add_field(name="Key System", value="🟢 Enabled" if enabled else "⚪ Disabled", inline=True)
    e.add_field(name="Key Expiry", value=f"{ks.get('expiryHours', 24)}h", inline=True)
    e.add_field(name="Max Devices/Key", value=str(ks.get("maxDevices", 1)), inline=True)
    view = OwnerPanelView(script_id, enabled)

    if as_edit:
        await interaction.response.edit_message(content=None, embed=e, view=view)
    else:
        await interaction.followup.send(embed=e, view=view, ephemeral=True)


class ScriptPickerSelect(discord.ui.Select):
    def __init__(self, scripts: list):
        options = [
            discord.SelectOption(label=s["id"], description="Key system ON" if s["keySystemEnabled"] else "Key system off")
            for s in scripts[:25]
        ]
        super().__init__(placeholder="Choose a script to manage...", options=options)

    async def callback(self, interaction: discord.Interaction):
        await send_owner_panel(interaction, self.values[0], as_edit=True)


class ScriptPickerView(discord.ui.View):
    def __init__(self, scripts: list):
        super().__init__(timeout=120)
        self.add_item(ScriptPickerSelect(scripts))


@bot.tree.command(name="panel", description="Manage a protected script — key system, keys, HWID resets, verify embed (owner only)")
@app_commands.describe(script_id="Leave empty to pick from your scripts")
async def panel_cmd(interaction: discord.Interaction, script_id: str = None):
    await interaction.response.defer(ephemeral=True)
    result = await api_get("/api/discord-bot/scripts", {"discordId": str(interaction.user.id)})
    if not result or not result.get("ok"):
        err = (result or {}).get("error")
        msg = "❌ You haven't connected your account yet — run `/connect` first." if err == "not_linked" else "❌ Couldn't load your scripts right now."
        await interaction.followup.send(msg, ephemeral=True)
        return

    scripts = result.get("scripts", [])
    if not scripts:
        await interaction.followup.send("You don't have any protected scripts yet.", ephemeral=True)
        return

    if script_id:
        if not any(s["id"] == script_id for s in scripts):
            await interaction.followup.send("❌ That script ID isn't on your account — check it, or run `/panel` with no argument to pick from a list.", ephemeral=True)
            return
        await send_owner_panel(interaction, script_id, as_edit=False)
    elif len(scripts) == 1:
        await send_owner_panel(interaction, scripts[0]["id"], as_edit=False)
    else:
        await interaction.followup.send("Pick a script to manage:", view=ScriptPickerView(scripts), ephemeral=True)


class GenerateKeyModal(discord.ui.Modal, title="Generate Key"):
    expiry_days = discord.ui.TextInput(label="Expiry in days (0 = never)", default="1", required=True, max_length=4)
    max_devices = discord.ui.TextInput(label="Max devices", default="1", required=True, max_length=2)
    note = discord.ui.TextInput(label="Note (optional)", required=False, max_length=100)

    def __init__(self, script_id: str):
        super().__init__()
        self.script_id = script_id

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        result = await api_post(f"/api/discord-bot/scripts/{self.script_id}/keys/generate", {
            "discordId": str(interaction.user.id),
            "expiryDays": self.expiry_days.value.strip() or "1",
            "maxDevices": self.max_devices.value.strip() or "1",
            "note": self.note.value.strip(),
        })
        if result and result.get("ok"):
            await interaction.followup.send(f"✅ Key generated:\n```{result['key']}```", ephemeral=True)
        else:
            await interaction.followup.send(f"❌ {(result or {}).get('error', 'Failed to generate key.')}", ephemeral=True)


class KeyActionModal(discord.ui.Modal):
    key = discord.ui.TextInput(label="Key", required=True, max_length=64)

    def __init__(self, script_id: str, action: str):
        super().__init__(title="Revoke Key" if action == "revoke" else "Reset HWID")
        self.script_id = script_id
        self.action = action

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        endpoint = "revoke" if self.action == "revoke" else "hwid-reset"
        result = await api_post(f"/api/discord-bot/scripts/{self.script_id}/keys/{endpoint}", {
            "discordId": str(interaction.user.id), "key": self.key.value.strip()
        })
        if result and result.get("ok"):
            await interaction.followup.send("✅ Done.", ephemeral=True)
        else:
            await interaction.followup.send(f"❌ {(result or {}).get('error', 'Failed — check the key and try again.')}", ephemeral=True)


class RolePickView(discord.ui.View):
    """Shown after 'Setup Verify Panel' — picks the role the public embed grants on redeem."""
    def __init__(self, script_id: str):
        super().__init__(timeout=120)
        self.script_id = script_id

    @discord.ui.select(cls=discord.ui.RoleSelect, placeholder="Choose the role verified buyers get...")
    async def role_select(self, interaction: discord.Interaction, select: discord.ui.RoleSelect):
        role = select.values[0]
        embed = discord.Embed(
            title="🔑 License Verification",
            description=(
                "Click **Redeem Key** and enter your license key to get verified.\n\n"
                "Already verified? Use **Get Role** to re-claim your role, "
                "**Reset HWID** to free up a device slot, or **Get Loader** for your loadstring."
            ),
            color=0x00ffcc
        )
        panel_view = discord.ui.View(timeout=None)
        panel_view.add_item(VerifyButton("redeem", self.script_id, role.id))
        panel_view.add_item(VerifyButton("role", self.script_id, role.id))
        panel_view.add_item(VerifyButton("hwid", self.script_id, role.id))
        panel_view.add_item(VerifyButton("loader", self.script_id, role.id))
        await interaction.channel.send(embed=embed, view=panel_view)
        await interaction.response.edit_message(content=f"✅ Verify panel posted in {interaction.channel.mention} for role **{role.name}**.", view=None)


class OwnerPanelView(discord.ui.View):
    def __init__(self, script_id: str, key_system_enabled: bool):
        super().__init__(timeout=300)
        self.script_id = script_id
        self.key_system_enabled = key_system_enabled
        self.toggle_btn.label = "Disable Key System" if key_system_enabled else "Enable Key System"
        self.toggle_btn.style = discord.ButtonStyle.danger if key_system_enabled else discord.ButtonStyle.success

    @discord.ui.button(label="Toggle Key System", style=discord.ButtonStyle.secondary, row=0)
    async def toggle_btn(self, interaction: discord.Interaction, _b):
        await interaction.response.defer()
        result = await api_post(f"/api/discord-bot/scripts/{self.script_id}/keysystem", {
            "discordId": str(interaction.user.id), "enabled": not self.key_system_enabled
        })
        if result and result.get("ok"):
            await send_owner_panel(interaction, self.script_id, as_edit=True)
        else:
            await interaction.followup.send("❌ Failed to update key system.", ephemeral=True)

    @discord.ui.button(label="Generate Key", style=discord.ButtonStyle.primary, row=0)
    async def genkey_btn(self, interaction: discord.Interaction, _b):
        await interaction.response.send_modal(GenerateKeyModal(self.script_id))

    @discord.ui.button(label="List Keys", style=discord.ButtonStyle.secondary, row=0)
    async def listkeys_btn(self, interaction: discord.Interaction, _b):
        await interaction.response.defer(ephemeral=True)
        result = await api_get(f"/api/discord-bot/scripts/{self.script_id}/keys", {"discordId": str(interaction.user.id)})
        keys = (result or {}).get("keys", [])
        if not keys:
            await interaction.followup.send("No keys yet.", ephemeral=True)
            return
        lines = [f"{STATUS_DOT.get(k['status'], '⚪')} `{k['key']}` — {k['status']} ({len(k['hwids'])}/{k['maxDevices']} devices)" for k in keys[:15]]
        await interaction.followup.send("\n".join(lines), ephemeral=True)

    @discord.ui.button(label="Revoke Key", style=discord.ButtonStyle.danger, row=1)
    async def revoke_btn(self, interaction: discord.Interaction, _b):
        await interaction.response.send_modal(KeyActionModal(self.script_id, "revoke"))

    @discord.ui.button(label="Reset HWID", style=discord.ButtonStyle.secondary, row=1)
    async def hwidreset_btn(self, interaction: discord.Interaction, _b):
        await interaction.response.send_modal(KeyActionModal(self.script_id, "hwid-reset"))

    @discord.ui.button(label="Setup Verify Panel", style=discord.ButtonStyle.success, row=2)
    async def setup_verify_btn(self, interaction: discord.Interaction, _b):
        if not interaction.guild:
            await interaction.response.send_message("❌ Run this inside a server, not in DMs.", ephemeral=True)
            return
        await interaction.response.send_message("Select the role members get when they verify a key:", view=RolePickView(self.script_id), ephemeral=True)


# ── Public verify embed — persistent buttons ──────────────────────────────────
# Uses discord.ui.DynamicItem (discord.py ≥ 2.4) so these buttons keep working
# after a bot restart with zero local state: every fact the button needs
# (which script, which role) is packed straight into its custom_id, and
# Discord.py reconstructs a fresh VerifyButton from that string on interaction
# via from_custom_id() — no database lookup needed for the button itself.
VERIFY_ID_RE = re.compile(r"^verify:(?P<action>redeem|role|hwid|loader):(?P<script_id>[a-f0-9]+):(?P<role_id>\d+)$")

_VERIFY_BUTTON_STYLE = {
    "redeem": (discord.ButtonStyle.primary, "Redeem Key", 0),
    "role":   (discord.ButtonStyle.secondary, "Get Role", 0),
    "hwid":   (discord.ButtonStyle.secondary, "Reset HWID", 1),
    "loader": (discord.ButtonStyle.success, "Get Loader", 1),
}


class VerifyButton(discord.ui.DynamicItem[discord.ui.Button], template=VERIFY_ID_RE):
    def __init__(self, action: str, script_id: str, role_id: int):
        style, label, row = _VERIFY_BUTTON_STYLE[action]
        super().__init__(discord.ui.Button(
            label=label, style=style, row=row,
            custom_id=f"verify:{action}:{script_id}:{role_id}",
        ))
        self.action = action
        self.script_id = script_id
        self.role_id = role_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match: re.Match):
        return cls(match["action"], match["script_id"], int(match["role_id"]))

    async def callback(self, interaction: discord.Interaction):
        if self.action == "redeem":
            await interaction.response.send_modal(RedeemKeyModal(self.script_id, self.role_id))
        elif self.action == "role":
            await _verify_get_role(interaction, self.script_id, self.role_id)
        elif self.action == "hwid":
            await _verify_reset_hwid(interaction, self.script_id)
        elif self.action == "loader":
            await _verify_get_loader(interaction, self.script_id)


class RedeemKeyModal(discord.ui.Modal, title="Redeem License Key"):
    key = discord.ui.TextInput(label="License Key", placeholder="OBFHUB-XXXX-XXXX-XXXX-XXXX", required=True, max_length=100)

    def __init__(self, script_id: str, role_id: int):
        super().__init__()
        self.script_id = script_id
        self.role_id = role_id

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        result = await api_post("/api/discord-bot/verify-key", {
            "scriptId": self.script_id, "key": self.key.value.strip(), "discordId": str(interaction.user.id)
        })
        if result and result.get("valid"):
            role = interaction.guild.get_role(self.role_id) if interaction.guild else None
            if role:
                try: await interaction.user.add_roles(role, reason="ObfuscatorHub key verified")
                except discord.Forbidden: pass
            role_name = role.name if role else "buyer"
            await interaction.followup.send(f"✅ Key verified! You've been given the **{role_name}** role.", ephemeral=True)
        else:
            reason = (result or {}).get("reason", "Verification failed — the site may be unreachable.")
            await interaction.followup.send(f"❌ {reason}", ephemeral=True)


async def _verify_get_role(interaction: discord.Interaction, script_id: str, role_id: int):
    await interaction.response.defer(ephemeral=True)
    result = await api_get("/api/discord-bot/my-redemption", {"scriptId": script_id, "discordId": str(interaction.user.id)})
    if result and result.get("verified"):
        role = interaction.guild.get_role(role_id) if interaction.guild else None
        if role:
            try: await interaction.user.add_roles(role, reason="ObfuscatorHub re-verify")
            except discord.Forbidden: pass
        role_name = role.name if role else "buyer"
        await interaction.followup.send(f"✅ You're verified — **{role_name}** role applied.", ephemeral=True)
    else:
        await interaction.followup.send("❌ No valid key on file for you here. Use **Redeem Key** first.", ephemeral=True)


async def _verify_reset_hwid(interaction: discord.Interaction, script_id: str):
    await interaction.response.defer(ephemeral=True)
    result = await api_post("/api/discord-bot/self-hwid-reset", {"scriptId": script_id, "discordId": str(interaction.user.id)})
    if result and result.get("ok"):
        await interaction.followup.send("✅ Your device slot has been reset — you can use your key on a new device now.", ephemeral=True)
    elif result and result.get("error") == "cooldown":
        mins = max(1, result.get("retryAfterSeconds", 0) // 60)
        await interaction.followup.send(f"⏳ You can reset again in about {mins} minute(s).", ephemeral=True)
    elif result and result.get("error") == "not_verified":
        await interaction.followup.send("❌ You haven't redeemed a key here yet.", ephemeral=True)
    else:
        await interaction.followup.send("❌ Something went wrong — try again later.", ephemeral=True)


async def _verify_get_loader(interaction: discord.Interaction, script_id: str):
    await interaction.response.defer(ephemeral=True)
    result = await api_get("/api/discord-bot/loader", {"scriptId": script_id, "discordId": str(interaction.user.id)})
    if result and result.get("ok"):
        await interaction.followup.send(f"```lua\n{result['loadstring']}\n```", ephemeral=True)
    else:
        await interaction.followup.send("❌ You need a verified key first — use **Redeem Key**.", ephemeral=True)


# =============================================================================
#  EVENTS
# =============================================================================
@bot.event
async def on_ready():
    bot.add_dynamic_items(VerifyButton)   # re-hydrates verify-embed buttons posted before any restart
    await bot.tree.sync()
    if not update_topgg.is_running(): update_topgg.start()
    print(f"Logged in as {bot.user}")
    invite = f"https://discord.com/api/oauth2/authorize?client_id={BOT_ID}&permissions=8&scope=bot%20applications.commands"
    try:
        owner = await bot.fetch_user(OWNER_ID)
        await owner.send(f"🤖 Online! Servers: {len(bot.guilds)}\nInvite: {invite}")
    except Exception as e: print(f"DM owner error: {e}")


@bot.event
async def on_guild_join(guild):
    try:
        ch = next((c for c in guild.text_channels if c.permissions_for(guild.me).create_instant_invite), None)
        if not ch: return
        inv = await ch.create_invite(max_age=0, max_uses=0)
        owner = await bot.fetch_user(OWNER_ID)
        await owner.send(f"📥 Joined **{guild.name}** ({guild.member_count} members)\nInvite: {inv.url}")
    except Exception as e: print(f"guild_join error: {e}")


@bot.event
async def on_message(message):
    if message.author.bot: return
    if bot.user in message.mentions:
        await message.reply(embed=discord.Embed(
            title="Script Obfuscator",
            description="Obfuscation & scripting tools.\nMade by **@shantipriyapal**.\nUse `/obfuscator` or `/loadstring`.",
            color=0x00ffcc))
    await bot.process_commands(message)


@tasks.loop(hours=12)
async def update_topgg():
    async with aiohttp.ClientSession() as s:
        await s.post(f"https://top.gg/api/bots/{BOT_ID}/stats",
            json={"server_count": len(bot.guilds)},
            headers={"Authorization": TOPGG_TOKEN, "Content-Type": "application/json"})

keep_alive()
bot.run(BOT_TOKEN)
