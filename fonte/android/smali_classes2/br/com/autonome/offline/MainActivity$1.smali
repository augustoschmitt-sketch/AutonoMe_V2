.class Lbr/com/autonome/offline/MainActivity$1;
.super Landroid/webkit/WebChromeClient;
.source "MainActivity.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lbr/com/autonome/offline/MainActivity;->onCreate(Landroid/os/Bundle;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lbr/com/autonome/offline/MainActivity;


# direct methods
.method constructor <init>(Lbr/com/autonome/offline/MainActivity;)V
    .locals 0
    .param p1, "this$0"    # Lbr/com/autonome/offline/MainActivity;

    .line 36
    iput-object p1, p0, Lbr/com/autonome/offline/MainActivity$1;->this$0:Lbr/com/autonome/offline/MainActivity;

    invoke-direct {p0}, Landroid/webkit/WebChromeClient;-><init>()V

    return-void
.end method


# virtual methods
.method public onShowFileChooser(Landroid/webkit/WebView;Landroid/webkit/ValueCallback;Landroid/webkit/WebChromeClient$FileChooserParams;)Z
    .locals 4
    .param p1, "view"    # Landroid/webkit/WebView;
    .param p3, "fileChooserParams"    # Landroid/webkit/WebChromeClient$FileChooserParams;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/webkit/WebView;",
            "Landroid/webkit/ValueCallback<",
            "[",
            "Landroid/net/Uri;",
            ">;",
            "Landroid/webkit/WebChromeClient$FileChooserParams;",
            ")Z"
        }
    .end annotation

    .line 43
    .local p2, "callback":Landroid/webkit/ValueCallback;, "Landroid/webkit/ValueCallback<[Landroid/net/Uri;>;"
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity$1;->this$0:Lbr/com/autonome/offline/MainActivity;

    invoke-static {v0}, Lbr/com/autonome/offline/MainActivity;->access$000(Lbr/com/autonome/offline/MainActivity;)Landroid/webkit/ValueCallback;

    move-result-object v0

    const/4 v1, 0x0

    if-eqz v0, :cond_0

    .line 44
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity$1;->this$0:Lbr/com/autonome/offline/MainActivity;

    invoke-static {v0}, Lbr/com/autonome/offline/MainActivity;->access$000(Lbr/com/autonome/offline/MainActivity;)Landroid/webkit/ValueCallback;

    move-result-object v0

    invoke-interface {v0, v1}, Landroid/webkit/ValueCallback;->onReceiveValue(Ljava/lang/Object;)V

    .line 46
    :cond_0
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity$1;->this$0:Lbr/com/autonome/offline/MainActivity;

    invoke-static {v0, p2}, Lbr/com/autonome/offline/MainActivity;->access$002(Lbr/com/autonome/offline/MainActivity;Landroid/webkit/ValueCallback;)Landroid/webkit/ValueCallback;

    .line 48
    :try_start_0
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity$1;->this$0:Lbr/com/autonome/offline/MainActivity;

    invoke-virtual {p3}, Landroid/webkit/WebChromeClient$FileChooserParams;->createIntent()Landroid/content/Intent;

    move-result-object v2

    const/16 v3, 0x3e9

    invoke-virtual {v0, v2, v3}, Lbr/com/autonome/offline/MainActivity;->startActivityForResult(Landroid/content/Intent;I)V
    :try_end_0
    .catch Landroid/content/ActivityNotFoundException; {:try_start_0 .. :try_end_0} :catch_0

    .line 49
    const/4 v0, 0x1

    return v0

    .line 50
    :catch_0
    move-exception v0

    .line 51
    .local v0, "error":Landroid/content/ActivityNotFoundException;
    iget-object v2, p0, Lbr/com/autonome/offline/MainActivity$1;->this$0:Lbr/com/autonome/offline/MainActivity;

    invoke-static {v2}, Lbr/com/autonome/offline/MainActivity;->access$000(Lbr/com/autonome/offline/MainActivity;)Landroid/webkit/ValueCallback;

    move-result-object v2

    invoke-interface {v2, v1}, Landroid/webkit/ValueCallback;->onReceiveValue(Ljava/lang/Object;)V

    .line 52
    iget-object v2, p0, Lbr/com/autonome/offline/MainActivity$1;->this$0:Lbr/com/autonome/offline/MainActivity;

    invoke-static {v2, v1}, Lbr/com/autonome/offline/MainActivity;->access$002(Lbr/com/autonome/offline/MainActivity;Landroid/webkit/ValueCallback;)Landroid/webkit/ValueCallback;

    .line 53
    iget-object v1, p0, Lbr/com/autonome/offline/MainActivity$1;->this$0:Lbr/com/autonome/offline/MainActivity;

    const-string v2, "N\u00e3o foi poss\u00edvel abrir a galeria de fotos."

    const/4 v3, 0x0

    invoke-static {v1, v2, v3}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object v1

    invoke-virtual {v1}, Landroid/widget/Toast;->show()V

    .line 54
    return v3
.end method
