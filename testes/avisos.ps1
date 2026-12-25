# Mostra se o Windows aceita os avisos do Vulto for Editors e quais estão na central de notificações
"registro: " + (Get-ItemProperty 'HKCU:\Software\Classes\AppUserModelId\Vulto.Editors' -ErrorAction SilentlyContinue).DisplayName
[void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
try { "situacao: " + [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Vulto.Editors').Setting } catch { "situacao: " + $_.Exception.Message }
try { foreach ($t in [Windows.UI.Notifications.ToastNotificationManager]::History.GetHistory('Vulto.Editors')) { "aviso: " + $t.Content.GetXml() } } catch { "historico: " + $_.Exception.Message }
