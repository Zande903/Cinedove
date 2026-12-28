plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

// Lo stesso codice della versione per computer, preso dalla cartella principale del progetto.
val codice = layout.buildDirectory.dir("cinema")
val copiaCodice by tasks.registering(Sync::class) {
    from(rootDir.parentFile) { include("*.py", "index.html", "scena/*", "chiave-tmdb.txt", "tmdb.svg") }
    into(codice)
}
tasks.matching { it.name.matches(Regex("(merge|generate|extract).*Python.*")) }.configureEach { dependsOn(copiaCodice) }

android {
    namespace = "it.cinemapadova"
    compileSdk = 36
    defaultConfig {
        applicationId = "io.github.zande903.cinedove"   // diverso dalla versione dev: le due app convivono
        minSdk = 24
        targetSdk = 35
        versionCode = 12
        versionName = "1.6.2"
        ndk { abiFilters += "arm64-v8a" }   // tutti i telefoni a 64 bit
    }
    signingConfigs {
        // Chiave di prova. Per aggiornare l'app senza disinstallarla serve sempre la stessa: non perdere il file.
        getByName("debug") { file("../firma.keystore").takeIf { it.exists() }?.let { storeFile = it } }
    }
    buildTypes { release { signingConfig = signingConfigs.getByName("debug") } }
}

chaquopy {
    defaultConfig {
        version = "3.14"
        pip { install("tzdata") }
    }
    sourceSets { getByName("main") { srcDir(codice) } }
}
