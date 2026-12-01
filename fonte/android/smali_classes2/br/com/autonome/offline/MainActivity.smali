.class public final Lbr/com/autonome/offline/MainActivity;
.super Landroid/app/Activity;
.source "MainActivity.java"


# static fields
.field private static final FILE_CHOOSER_REQUEST_CODE:I = 0x3e9


# instance fields
.field private filePathCallback:Landroid/webkit/ValueCallback;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Landroid/webkit/ValueCallback<",
            "[",
            "Landroid/net/Uri;",
            ">;"
        }
    .end annotation
.end field

.field private webView:Landroid/webkit/WebView;


# direct methods
.method public constructor <init>()V
    .locals 0

    .line 19
    invoke-direct {p0}, Landroid/app/Activity;-><init>()V

    return-void
.end method

.method static synthetic access$000(Lbr/com/autonome/offline/MainActivity;)Landroid/webkit/ValueCallback;
    .locals 1
    .param p0, "x0"    # Lbr/com/autonome/offline/MainActivity;

    .line 19
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->filePathCallback:Landroid/webkit/ValueCallback;

    return-object v0
.end method

.method static synthetic access$002(Lbr/com/autonome/offline/MainActivity;Landroid/webkit/ValueCallback;)Landroid/webkit/ValueCallback;
    .locals 0
    .param p0, "x0"    # Lbr/com/autonome/offline/MainActivity;
    .param p1, "x1"    # Landroid/webkit/ValueCallback;

    .line 19
    iput-object p1, p0, Lbr/com/autonome/offline/MainActivity;->filePathCallback:Landroid/webkit/ValueCallback;

    return-object p1
.end method


# virtual methods
.method protected onActivityResult(IILandroid/content/Intent;)V
    .locals 3
    .param p1, "requestCode"    # I
    .param p2, "resultCode"    # I
    .param p3, "data"    # Landroid/content/Intent;

    .line 93
    const/16 v0, 0x3e9

    if-ne p1, v0, :cond_1

    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->filePathCallback:Landroid/webkit/ValueCallback;

    if-eqz v0, :cond_1

    .line 94
    const/4 v0, -0x1

    const/4 v1, 0x0

    if-ne p2, v0, :cond_0

    .line 95
    invoke-static {p2, p3}, Landroid/webkit/WebChromeClient$FileChooserParams;->parseResult(ILandroid/content/Intent;)[Landroid/net/Uri;

    move-result-object v0

    goto :goto_0

    .line 96
    :cond_0
    move-object v0, v1

    :goto_0
    nop

    .line 97
    .local v0, "results":[Landroid/net/Uri;
    iget-object v2, p0, Lbr/com/autonome/offline/MainActivity;->filePathCallback:Landroid/webkit/ValueCallback;

    invoke-interface {v2, v0}, Landroid/webkit/ValueCallback;->onReceiveValue(Ljava/lang/Object;)V

    .line 98
    iput-object v1, p0, Lbr/com/autonome/offline/MainActivity;->filePathCallback:Landroid/webkit/ValueCallback;

    .line 99
    return-void

    .line 101
    .end local v0    # "results":[Landroid/net/Uri;
    :cond_1
    invoke-super {p0, p1, p2, p3}, Landroid/app/Activity;->onActivityResult(IILandroid/content/Intent;)V

    .line 102
    return-void
.end method

.method public onBackPressed()V
    .locals 1

    .line 106
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-virtual {v0}, Landroid/webkit/WebView;->canGoBack()Z

    move-result v0

    if-eqz v0, :cond_0

    .line 107
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-virtual {v0}, Landroid/webkit/WebView;->goBack()V

    goto :goto_0

    .line 109
    :cond_0
    invoke-super {p0}, Landroid/app/Activity;->onBackPressed()V

    .line 111
    :goto_0
    return-void
.end method

.method protected onCreate(Landroid/os/Bundle;)V
    .locals 6
    .param p1, "savedInstanceState"    # Landroid/os/Bundle;

    .line 26
    invoke-super {p0, p1}, Landroid/app/Activity;->onCreate(Landroid/os/Bundle;)V

    .line 27
    invoke-virtual {p0}, Lbr/com/autonome/offline/MainActivity;->getWindow()Landroid/view/Window;

    move-result-object v0

    .line 28
    .local v0, "window":Landroid/view/Window;
    const/16 v1, 0xf6

    const/16 v2, 0xf7

    const/16 v3, 0xf5

    invoke-static {v1, v2, v3}, Landroid/graphics/Color;->rgb(III)I

    move-result v4

    invoke-virtual {v0, v4}, Landroid/view/Window;->setStatusBarColor(I)V

    .line 29
    invoke-static {v1, v2, v3}, Landroid/graphics/Color;->rgb(III)I

    move-result v4

    invoke-virtual {v0, v4}, Landroid/view/Window;->setNavigationBarColor(I)V

    .line 30
    invoke-virtual {v0}, Landroid/view/Window;->getDecorView()Landroid/view/View;

    move-result-object v4

    const/16 v5, 0x2000

    invoke-virtual {v4, v5}, Landroid/view/View;->setSystemUiVisibility(I)V

    .line 32
    new-instance v4, Landroid/widget/FrameLayout;

    invoke-direct {v4, p0}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;)V

    .line 33
    .local v4, "root":Landroid/widget/FrameLayout;
    new-instance v5, Landroid/webkit/WebView;

    invoke-direct {v5, p0}, Landroid/webkit/WebView;-><init>(Landroid/content/Context;)V

    iput-object v5, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    .line 34
    iget-object v5, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-static {v1, v2, v3}, Landroid/graphics/Color;->rgb(III)I

    move-result v1

    invoke-virtual {v5, v1}, Landroid/webkit/WebView;->setBackgroundColor(I)V

    .line 35
    iget-object v1, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    new-instance v2, Lbr/com/autonome/offline/MainActivity$2;

    invoke-direct {v2}, Lbr/com/autonome/offline/MainActivity$2;-><init>()V

    invoke-virtual {v1, v2}, Landroid/webkit/WebView;->setWebViewClient(Landroid/webkit/WebViewClient;)V

    .line 36
    iget-object v1, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    new-instance v2, Lbr/com/autonome/offline/MainActivity$1;

    invoke-direct {v2, p0}, Lbr/com/autonome/offline/MainActivity$1;-><init>(Lbr/com/autonome/offline/MainActivity;)V

    invoke-virtual {v1, v2}, Landroid/webkit/WebView;->setWebChromeClient(Landroid/webkit/WebChromeClient;)V

    .line 59
    iget-object v1, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-virtual {v1}, Landroid/webkit/WebView;->getSettings()Landroid/webkit/WebSettings;

    move-result-object v1

    .line 60
    .local v1, "settings":Landroid/webkit/WebSettings;
    const/4 v2, 0x1

    invoke-virtual {v1, v2}, Landroid/webkit/WebSettings;->setJavaScriptEnabled(Z)V

    .line 61
    invoke-virtual {v1, v2}, Landroid/webkit/WebSettings;->setDomStorageEnabled(Z)V

    .line 62
    invoke-virtual {v1, v2}, Landroid/webkit/WebSettings;->setDatabaseEnabled(Z)V

    .line 63
    invoke-virtual {v1, v2}, Landroid/webkit/WebSettings;->setAllowFileAccess(Z)V

    .line 64
    const/4 v3, 0x0

    invoke-virtual {v1, v3}, Landroid/webkit/WebSettings;->setAllowContentAccess(Z)V

    .line 65
    invoke-virtual {v1, v3}, Landroid/webkit/WebSettings;->setAllowFileAccessFromFileURLs(Z)V

    .line 66
    invoke-virtual {v1, v3}, Landroid/webkit/WebSettings;->setAllowUniversalAccessFromFileURLs(Z)V

    .line 67
    invoke-virtual {v1, v3}, Landroid/webkit/WebSettings;->setJavaScriptCanOpenWindowsAutomatically(Z)V

    .line 68
    invoke-virtual {v1, v3}, Landroid/webkit/WebSettings;->setSupportMultipleWindows(Z)V

    .line 69
    invoke-virtual {v1, v2}, Landroid/webkit/WebSettings;->setMixedContentMode(I)V

    .line 71
    iget-object v2, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    new-instance v3, Landroid/widget/FrameLayout$LayoutParams;

    const/4 v5, -0x1

    invoke-direct {v3, v5, v5}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v4, v2, v3}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 75
    invoke-virtual {p0, v4}, Lbr/com/autonome/offline/MainActivity;->setContentView(Landroid/view/View;)V

    .line 77
    if-nez p1, :cond_1

    .line 78
    const-string v2, ""

    .line 79
    .local v2, "appUrl":Ljava/lang/String;
    iget-object v3, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-virtual {v2}, Ljava/lang/String;->isEmpty()Z

    move-result v5

    if-eqz v5, :cond_0

    const-string v5, "file:///android_asset/index.html"

    goto :goto_0

    :cond_0
    move-object v5, v2

    :goto_0
    invoke-virtual {v3, v5}, Landroid/webkit/WebView;->loadUrl(Ljava/lang/String;)V

    .line 80
    .end local v2    # "appUrl":Ljava/lang/String;
    goto :goto_1

    .line 81
    :cond_1
    iget-object v2, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-virtual {v2, p1}, Landroid/webkit/WebView;->restoreState(Landroid/os/Bundle;)Landroid/webkit/WebBackForwardList;

    .line 83
    :goto_1
    return-void
.end method

.method protected onDestroy()V
    .locals 2

    .line 115
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->filePathCallback:Landroid/webkit/ValueCallback;

    const/4 v1, 0x0

    if-eqz v0, :cond_0

    .line 116
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->filePathCallback:Landroid/webkit/ValueCallback;

    invoke-interface {v0, v1}, Landroid/webkit/ValueCallback;->onReceiveValue(Ljava/lang/Object;)V

    .line 117
    iput-object v1, p0, Lbr/com/autonome/offline/MainActivity;->filePathCallback:Landroid/webkit/ValueCallback;

    .line 119
    :cond_0
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    if-eqz v0, :cond_1

    .line 120
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-virtual {v0}, Landroid/webkit/WebView;->stopLoading()V

    .line 121
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-virtual {v0}, Landroid/webkit/WebView;->destroy()V

    .line 122
    iput-object v1, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    .line 124
    :cond_1
    invoke-super {p0}, Landroid/app/Activity;->onDestroy()V

    .line 125
    return-void
.end method

.method protected onSaveInstanceState(Landroid/os/Bundle;)V
    .locals 1
    .param p1, "outState"    # Landroid/os/Bundle;

    .line 87
    iget-object v0, p0, Lbr/com/autonome/offline/MainActivity;->webView:Landroid/webkit/WebView;

    invoke-virtual {v0, p1}, Landroid/webkit/WebView;->saveState(Landroid/os/Bundle;)Landroid/webkit/WebBackForwardList;

    .line 88
    invoke-super {p0, p1}, Landroid/app/Activity;->onSaveInstanceState(Landroid/os/Bundle;)V

    .line 89
    return-void
.end method
