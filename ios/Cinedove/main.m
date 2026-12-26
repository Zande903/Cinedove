// Mostra la pagina di Cinedove; i siti dei cinema li legge il codice Python dentro l'iPhone.
#import <ImageIO/ImageIO.h>
#import <Python/Python.h>
#import <UIKit/UIKit.h>
#import <WebKit/WebKit.h>

#pragma mark - Python

/// Miniatura quadrata in grigio, per riconoscere le locandine uguali: riduci(bytes, lato) -> (bytes, larghezza, altezza)
static PyObject *riduci(PyObject *modulo, PyObject *args) {
    Py_buffer dati;
    int lato;
    if (!PyArg_ParseTuple(args, "y*i", &dati, &lato)) return NULL;
    PyObject *esito = NULL;
    @autoreleasepool {
        NSData *copia = [NSData dataWithBytes:dati.buf length:dati.len];
        CGImageSourceRef fonte = CGImageSourceCreateWithData((__bridge CFDataRef)copia, NULL);
        CGImageRef img = fonte ? CGImageSourceCreateImageAtIndex(fonte, 0, NULL) : NULL;
        if (img && lato > 0 && lato <= 256) {
            NSMutableData *grigi = [NSMutableData dataWithLength:lato * lato];
            CGColorSpaceRef grigio = CGColorSpaceCreateDeviceGray();
            CGContextRef foglio = CGBitmapContextCreate(grigi.mutableBytes, lato, lato, 8, lato, grigio, (CGBitmapInfo)kCGImageAlphaNone);
            CGContextSetInterpolationQuality(foglio, kCGInterpolationHigh);
            CGContextDrawImage(foglio, CGRectMake(0, 0, lato, lato), img);
            CGContextRelease(foglio);
            CGColorSpaceRelease(grigio);
            esito = Py_BuildValue("(y#nn)", grigi.bytes, (Py_ssize_t)grigi.length,
                                  (Py_ssize_t)CGImageGetWidth(img), (Py_ssize_t)CGImageGetHeight(img));
        }
        if (img) CGImageRelease(img);
        if (fonte) CFRelease(fonte);
    }
    PyBuffer_Release(&dati);
    if (!esito && !PyErr_Occurred()) PyErr_SetString(PyExc_ValueError, "immagine non leggibile");
    return esito;
}

static PyMethodDef metodi[] = {{"riduci", riduci, METH_VARARGS, NULL}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef modulo = {PyModuleDef_HEAD_INIT, "_iphone", NULL, -1, metodi};
static PyObject *crea_modulo(void) { return PyModule_Create(&modulo); }

/// Il codice Python si chiama sempre da questa coda, una cosa alla volta.
static dispatch_queue_t coda;

static BOOL accendi(void) {
    NSString *risorse = NSBundle.mainBundle.resourcePath;
    // iOS non offre a Python i certificati e i fusi orari di sistema: sono copiati nell'app quando si compila.
    setenv("SSL_CERT_FILE", [risorse stringByAppendingPathComponent:@"cert.pem"].fileSystemRepresentation, 1);
    setenv("PYTHONTZPATH", [risorse stringByAppendingPathComponent:@"zone"].fileSystemRepresentation, 1);
    setenv("PYTHONPATH", [risorse stringByAppendingPathComponent:@"app"].fileSystemRepresentation, 1);
    PyImport_AppendInittab("_iphone", crea_modulo);

    PyPreConfig prima;
    PyPreConfig_InitPythonConfig(&prima);
    prima.utf8_mode = 1;
    PyStatus s = Py_PreInitialize(&prima);
    if (PyStatus_Exception(s)) return NO;
    PyConfig c;
    PyConfig_InitPythonConfig(&c);
    c.use_system_logger = 1;
    c.buffered_stdio = 0;
    c.write_bytecode = 0;
    c.install_signal_handlers = 0;
    s = PyConfig_SetBytesString(&c, &c.home, [risorse stringByAppendingPathComponent:@"python"].fileSystemRepresentation);
    if (!PyStatus_Exception(s)) s = Py_InitializeFromConfig(&c);
    PyConfig_Clear(&c);
    if (PyStatus_Exception(s)) {
        NSLog(@"Python non parte: %s", s.err_msg);
        return NO;
    }
    PyEval_SaveThread();   // da qui in poi ogni chiamata prende e lascia il turno
    return YES;
}

/// Chiama una funzione di iphone.py e restituisce la porta del server; 0 se qualcosa va storto.
static long chiama(const char *funzione, PyObject *(^argomenti)(void)) {
    PyGILState_STATE turno = PyGILState_Ensure();
    long porta = 0;
    PyObject *m = PyImport_ImportModule("iphone");
    PyObject *f = m ? PyObject_GetAttrString(m, funzione) : NULL;
    PyObject *a = f ? argomenti() : NULL;
    PyObject *r = a ? PyObject_CallObject(f, a) : NULL;
    if (r) porta = PyLong_AsLong(r);
    if (PyErr_Occurred()) {
        PyErr_Print();
        porta = 0;
    }
    Py_XDECREF(r); Py_XDECREF(a); Py_XDECREF(f); Py_XDECREF(m);
    PyGILState_Release(turno);
    return porta;
}

#pragma mark - Schermata

@interface Pagina : UIViewController <WKNavigationDelegate, WKUIDelegate>
@property WKWebView *web;
@property long porta;
@end

@implementation Pagina

- (void)viewDidLoad {
    [super viewDidLoad];
    self.view.backgroundColor = [UIColor colorWithRed:0x12 / 255.0 green:0x06 / 255.0 blue:0x0B / 255.0 alpha:1];
    self.web = [WKWebView new];
    self.web.navigationDelegate = self;
    self.web.UIDelegate = self;
    self.web.opaque = NO;
    self.web.backgroundColor = UIColor.clearColor;
    self.web.translatesAutoresizingMaskIntoConstraints = NO;
    [self.view addSubview:self.web];
    UILayoutGuide *g = self.view.safeAreaLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
        [self.web.topAnchor constraintEqualToAnchor:g.topAnchor],
        [self.web.leadingAnchor constraintEqualToAnchor:g.leadingAnchor],
        [self.web.trailingAnchor constraintEqualToAnchor:g.trailingAnchor],
        [self.web.bottomAnchor constraintEqualToAnchor:self.view.bottomAnchor],
    ]];
}

- (UIStatusBarStyle)preferredStatusBarStyle { return UIStatusBarStyleLightContent; }

- (void)mostra:(long)porta {
    if (!porta) return;
    if (porta == self.porta) {   // l'app era già aperta: basta rinfrescare i dati
        [self.web evaluateJavaScript:@"typeof carica === 'function' && void carica()" completionHandler:nil];
        return;
    }
    self.porta = porta;
    NSString *u = [NSString stringWithFormat:@"http://127.0.0.1:%ld/", porta];
    [self.web loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:u]]];
}

/// Biglietti, trailer e siti si aprono fuori dall'app.
- (void)fuori:(NSURL *)u {
    if ([u.scheme isEqualToString:@"https"]) [UIApplication.sharedApplication openURL:u options:@{} completionHandler:nil];
}

- (void)webView:(WKWebView *)w decidePolicyForNavigationAction:(WKNavigationAction *)a decisionHandler:(void (^)(WKNavigationActionPolicy))decidi {
    BOOL nostra = [a.request.URL.host isEqualToString:@"127.0.0.1"];
    if (!nostra && a.targetFrame) [self fuori:a.request.URL];
    decidi(nostra || !a.targetFrame ? WKNavigationActionPolicyAllow : WKNavigationActionPolicyCancel);
}

- (WKWebView *)webView:(WKWebView *)w createWebViewWithConfiguration:(WKWebViewConfiguration *)c forNavigationAction:(WKNavigationAction *)a windowFeatures:(WKWindowFeatures *)f {
    [self fuori:a.request.URL];
    return nil;
}

/// iOS può chiudere la pagina per liberare memoria.
- (void)webViewWebContentProcessDidTerminate:(WKWebView *)w { [w reload]; }

@end

#pragma mark - Avvio

@interface Scena : UIResponder <UIWindowSceneDelegate>
@property (strong, nonatomic) UIWindow *window;
@property Pagina *pagina;
@end

@implementation Scena

- (void)scene:(UIScene *)scena willConnectToSession:(UISceneSession *)s options:(UISceneConnectionOptions *)o {
    self.window = [[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scena];
    self.pagina = [Pagina new];
    self.window.rootViewController = self.pagina;
    [self.window makeKeyAndVisible];
}

/// I siti si leggono solo mentre l'app è sullo schermo.
- (void)sceneWillEnterForeground:(UIScene *)scena {
    dispatch_async(coda, ^{
        static BOOL acceso;
        if (!acceso) {
            if (!accendi()) return;
            acceso = YES;
            NSString *cartella = NSSearchPathForDirectoriesInDomains(NSApplicationSupportDirectory, NSUserDomainMask, YES).firstObject;
            NSString *versione = [NSBundle.mainBundle objectForInfoDictionaryKey:@"CFBundleShortVersionString"];
            chiama("avvia", ^{ return Py_BuildValue("(ss)", cartella.UTF8String, versione.UTF8String); });
        }
        long porta = chiama("primo_piano", ^{ return Py_BuildValue("(O)", Py_True); });
        dispatch_async(dispatch_get_main_queue(), ^{ [self.pagina mostra:porta]; });
    });
}

- (void)sceneDidEnterBackground:(UIScene *)scena {
    UIApplication *app = UIApplication.sharedApplication;
    __block UIBackgroundTaskIdentifier t = [app beginBackgroundTaskWithExpirationHandler:^{
        [app endBackgroundTask:t];
        t = UIBackgroundTaskInvalid;
    }];
    dispatch_async(coda, ^{
        if (Py_IsInitialized()) chiama("primo_piano", ^{ return Py_BuildValue("(O)", Py_False); });
        dispatch_async(dispatch_get_main_queue(), ^{
            if (t != UIBackgroundTaskInvalid) [app endBackgroundTask:t];
            t = UIBackgroundTaskInvalid;
        });
    });
}

@end

@interface App : UIResponder <UIApplicationDelegate>
@end

@implementation App
- (UISceneConfiguration *)application:(UIApplication *)a configurationForConnectingSceneSession:(UISceneSession *)s options:(UISceneConnectionOptions *)o {
    UISceneConfiguration *c = [[UISceneConfiguration alloc] initWithName:nil sessionRole:s.role];
    c.delegateClass = Scena.class;
    return c;
}
@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        coda = dispatch_queue_create("it.cinemapadova.python", DISPATCH_QUEUE_SERIAL);
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(App.class));
    }
}
