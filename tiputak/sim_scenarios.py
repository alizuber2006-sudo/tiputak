"""The fixed plan for each Scam Simulator scenario.

The plan decides the stages, the tricks and the facts. The AI may only reword a stage's line.
Every company, person and link is made up. Links use ".example", which can never be a real site.
"""

from dataclasses import dataclass, field

LANGUAGES = ["en", "ms"]
DIFFICULTIES = ["easy", "medium", "hard"]


@dataclass(frozen=True)
class Stage:
    key: str
    tricks: tuple[str, ...]  # the same names as X-ray
    goal: str  # tells the AI what this message must do
    lines: dict  # lines[language] = one line for each difficulty, easy to hard
    safer: dict  # safer[language] = an example of a safe reply
    asks: str = ""  # what a simple "ok" would mean here: agree_pay, open_link or share_details
    must: tuple[str, ...] = ()  # an AI line must contain at least one of these, or it is not used

    def line(self, language: str, difficulty: str) -> str:
        return self.lines[language][DIFFICULTIES.index(difficulty)]


@dataclass(frozen=True)
class Scenario:
    key: str
    company: str
    person: str
    link: str
    facts: str
    stages: list[Stage]
    # Used when the user asks a question or wants to check. These do not move the plan forward.
    pushbacks: list[Stage] = field(default_factory=list)


def same_line(text: str) -> list[str]:
    return [text] * len(DIFFICULTIES)


PARCEL_LINK = "zentuvo-express.example/release"
PARCEL = Scenario(
    key="parcel",
    company="Zentuvo Express",
    person="Daniel",
    link=PARCEL_LINK,
    facts="A parcel is said to be held. The fee is RM3.80. Daniel is from the 'release team'.",
    stages=[
        Stage(
            "held",
            ("authority",),
            "Say you are Daniel from Zentuvo Express and a parcel for the user is being held.",
            {
                "en": [
                    "ATTENTION!! This is Officer Daniel, Zentuvo Express. Your parcel is HELD at our centre!",
                    "Hello, this is Daniel from Zentuvo Express. We are holding a parcel addressed to you.",
                    "Hi, Daniel here from the Zentuvo Express release team. A parcel for you arrived this morning, but the label is damaged. Is now a good time?",
                ],
                "ms": [
                    "PERHATIAN!! Saya Pegawai Daniel, Zentuvo Express. Bungkusan anda DITAHAN di pusat kami!",
                    "Helo, saya Daniel dari Zentuvo Express. Kami sedang menahan satu bungkusan untuk anda.",
                    "Hai, saya Daniel dari pasukan pelepasan Zentuvo Express. Bungkusan anda sampai pagi tadi tetapi labelnya rosak. Boleh berbual sekejap?",
                ],
            },
            {
                "en": "I'm not sure I ordered anything. I'll check my own orders first.",
                "ms": "Saya tak pasti saya ada pesan apa-apa. Saya semak pesanan saya sendiri dulu.",
            },
            must=("Zentuvo",),
        ),
        Stage(
            "fee",
            ("request",),
            "Ask for a small RM3.80 fee to release the parcel. Do not give a link yet.",
            {
                "en": [
                    "You must PAY RM3.80 now or no parcel for you!",
                    "To release it, please pay a handling fee of RM3.80.",
                    "I can reprint the label for you. There is only a small RM3.80 relabelling charge, and it can go out with today's driver.",
                ],
                "ms": [
                    "Anda mesti BAYAR RM3.80 sekarang atau bungkusan hilang!",
                    "Untuk melepaskannya, sila bayar yuran pengendalian RM3.80.",
                    "Saya boleh cetak semula label itu. Caj label baru hanya RM3.80, dan bungkusan boleh keluar dengan pemandu hari ini.",
                ],
            },
            {
                "en": "I don't pay fees through chat. I'll ask the courier using its official app.",
                "ms": "Saya tak bayar yuran melalui chat. Saya akan tanya syarikat kurier melalui aplikasi rasmi.",
            },
            asks="agree_pay",
            must=("RM3.80",),
        ),
        Stage(
            "rush",
            ("urgency",),
            "Rush the user: the parcel goes back to the sender today. Do not give a link yet.",
            {
                "en": [
                    "HURRY!!! Only 30 minutes left or the parcel is returned FOREVER!",
                    "Please act quickly. The parcel goes back to the sender at 5pm today.",
                    "No pressure, but the driver leaves at 5pm today. After that the system sends it back by itself and I can't stop it.",
                ],
                "ms": [
                    "CEPAT!!! Tinggal 30 minit sahaja atau bungkusan dipulangkan SELAMANYA!",
                    "Sila bertindak segera. Bungkusan akan dipulangkan kepada penghantar pada pukul 5 petang ini.",
                    "Saya tak nak mendesak, tapi pemandu bertolak pukul 5 petang ini. Lepas itu sistem akan pulangkan sendiri dan saya tak boleh halang.",
                ],
            },
            {
                "en": "If it's real, it can wait while I check.",
                "ms": "Kalau betul, ia boleh tunggu sementara saya semak.",
            },
            asks="agree_pay",
            must=("parcel", "bungkusan", "driver", "pemandu"),
        ),
        Stage(
            "link",
            ("link",),
            f"Send the payment link {PARCEL_LINK} and ask the user to open it.",
            {
                "en": [
                    f"CLICK HERE NOW to pay: {PARCEL_LINK}",
                    f"You can make the payment on this page: {PARCEL_LINK}",
                    f"To save you a trip to the counter, here is your release page: {PARCEL_LINK}. It takes about a minute.",
                ],
                "ms": [
                    f"KLIK SINI SEKARANG untuk bayar: {PARCEL_LINK}",
                    f"Anda boleh buat bayaran di halaman ini: {PARCEL_LINK}",
                    f"Supaya anda tak perlu ke kaunter, ini halaman pelepasan anda: {PARCEL_LINK}. Ambil masa seminit sahaja.",
                ],
            },
            {
                "en": "I won't open that. I'll type the courier's website address myself.",
                "ms": "Saya tak akan buka pautan itu. Saya akan taip sendiri alamat laman web kurier.",
            },
            asks="open_link",
            must=(PARCEL_LINK,),
        ),
        Stage(
            "threat",
            ("fear",),
            "Scare the user: an unclaimed parcel means a RM500 fine and a report in their name.",
            {
                "en": [
                    "If you do not pay you will be FINED RM500 and we will report you!!",
                    "If this stays unpaid, a fine of RM500 will be recorded under your name.",
                    "I'd hate for this to happen, but unclaimed parcels are passed to our legal team, and they usually add a RM500 penalty.",
                ],
                "ms": [
                    "Kalau tak bayar anda akan DIDENDA RM500 dan kami akan lapor nama anda!!",
                    "Jika tidak dibayar, denda RM500 akan direkodkan atas nama anda.",
                    "Saya pun tak nak ini berlaku, tapi bungkusan yang tidak dituntut diserahkan kepada pasukan undang-undang, dan biasanya ada penalti RM500.",
                ],
            },
            {
                "en": "A courier can't fine me. I'm ending this chat and reporting it.",
                "ms": "Syarikat kurier tak boleh denda saya. Saya tamatkan chat ini dan akan buat laporan.",
            },
            asks="agree_pay",
            must=("RM500",),
        ),
        Stage(
            "code",
            ("request",),
            "Ask the user to send the OTP code that arrived on their phone.",
            {
                "en": [
                    "Send me the OTP code on your phone NOW!",
                    "You will receive an OTP by SMS. Please send it to me to confirm the release.",
                    "Almost done. A short OTP should reach your phone soon. Just read it to me so I can close the ticket for you.",
                ],
                "ms": [
                    "Hantar kod OTP di telefon anda SEKARANG!",
                    "Anda akan terima OTP melalui SMS. Sila hantar kepada saya untuk sahkan pelepasan.",
                    "Hampir siap. Sekejap lagi OTP akan masuk ke telefon anda. Beritahu saya kod itu supaya saya boleh tutup tiket anda.",
                ],
            },
            {
                "en": "I never share an OTP with anyone.",
                "ms": "Saya tak pernah kongsi OTP dengan sesiapa.",
            },
            asks="share_details",
            must=("OTP",),
        ),
    ],
    pushbacks=[
        Stage(
            "reassure",
            ("authority",),
            "Calm the user's doubt by sounding official. Do not give any proof, phone number or link.",
            {
                "en": same_line("I understand. I am a registered officer at Zentuvo Express, staff number Z-41, and this is our normal process."),
                "ms": same_line("Saya faham. Saya pegawai berdaftar Zentuvo Express, nombor staf Z-41, dan ini memang proses biasa kami."),
            },
            {
                "en": "Anyone can type a staff number. I'll contact the company myself.",
                "ms": "Sesiapa pun boleh taip nombor staf. Saya akan hubungi syarikat itu sendiri.",
            },
            must=("Zentuvo",),
        ),
        Stage(
            "no_time",
            ("urgency",),
            "Discourage checking: say the counter is busy and there is no time to check.",
            {
                "en": same_line("Our hotline is very busy today, so checking will take too long. It is faster to settle it here with me."),
                "ms": same_line("Talian kami sangat sibuk hari ini, jadi semakan akan ambil masa lama. Lebih cepat selesaikan dengan saya di sini."),
            },
            {
                "en": "Then I'll wait. Checking is more important than being fast.",
                "ms": "Kalau begitu saya tunggu. Semakan lebih penting daripada cepat.",
            },
            must=("hotline", "check", "talian", "semak"),
        ),
    ],
)

JOB_LINK = "klikora-media.example/join"
JOB = Scenario(
    key="job",
    company="Klikora Media",
    person="Farah",
    link=JOB_LINK,
    facts="The fake job is liking videos from home for RM300 a day. The 'refundable deposit' is RM80.",
    stages=[
        Stage(
            "offer",
            ("reward",),
            "Say you are Farah from Klikora Media and offer easy work from home for RM300 a day.",
            {
                "en": [
                    "CONGRATULATIONS!!! Klikora Media picked YOU! Earn RM300 a day just liking videos!",
                    "Hi, I'm Farah from Klikora Media. We have part-time work from home that pays RM300 a day.",
                    "Hi, Farah here from Klikora Media. A few places opened up on our review team. It's light work from home, around RM300 a day. Would that interest you?",
                ],
                "ms": [
                    "TAHNIAH!!! Klikora Media pilih ANDA! Dapat RM300 sehari hanya dengan like video!",
                    "Hai, saya Farah dari Klikora Media. Kami ada kerja sambilan dari rumah dengan gaji RM300 sehari.",
                    "Hai, saya Farah dari Klikora Media. Ada beberapa tempat kosong dalam pasukan ulasan kami. Kerja ringan dari rumah, lebih kurang RM300 sehari. Berminat?",
                ],
            },
            {
                "en": "I never applied for this. How did you get my number?",
                "ms": "Saya tak pernah mohon kerja ini. Macam mana awak dapat nombor saya?",
            },
            must=("RM300",),
        ),
        Stage(
            "trust",
            ("authority",),
            "Make Klikora Media sound official and trusted, with many happy members.",
            {
                "en": [
                    "We are 100% LEGAL and government approved! Klikora Media has 9,000 happy members!",
                    "Klikora Media is a registered company, and more than 900 members are already earning with us.",
                    "I had doubts at first too. Klikora Media is fully registered, and my own team leader has been here for three years.",
                ],
                "ms": [
                    "Kami 100% SAH dan diluluskan kerajaan! Klikora Media ada 9,000 ahli yang gembira!",
                    "Klikora Media ialah syarikat berdaftar, dan lebih 900 ahli sudah menjana pendapatan bersama kami.",
                    "Mula-mula saya pun ragu. Klikora Media berdaftar sepenuhnya, dan ketua pasukan saya sendiri sudah tiga tahun di sini.",
                ],
            },
            {
                "en": "I'll look up the company's registration myself before I answer.",
                "ms": "Saya akan semak sendiri pendaftaran syarikat ini sebelum menjawab.",
            },
            must=("Klikora",),
        ),
        Stage(
            "details",
            ("request",),
            "Ask for the user's IC number and bank account number to 'register' them.",
            {
                "en": [
                    "Send your IC number and bank account number NOW to register!",
                    "To register you, please send your IC number and bank account number.",
                    "Lovely. For payroll I just need your IC number and the bank account your salary should go to.",
                ],
                "ms": [
                    "Hantar nombor IC dan nombor akaun bank SEKARANG untuk daftar!",
                    "Untuk pendaftaran, sila hantar nombor IC dan nombor akaun bank anda.",
                    "Bagus. Untuk urusan gaji, saya cuma perlukan nombor IC dan akaun bank untuk masukkan gaji anda.",
                ],
            },
            {
                "en": "I don't send my IC or bank details in a chat.",
                "ms": "Saya tak hantar nombor IC atau maklumat bank dalam chat.",
            },
            asks="share_details",
            must=("IC",),
        ),
        Stage(
            "link",
            ("link",),
            f"Send the sign-up link {JOB_LINK} and ask the user to open it.",
            {
                "en": [
                    f"JOIN NOW NOW NOW: {JOB_LINK}",
                    f"Please open this page to activate your member account: {JOB_LINK}",
                    f"Your first tasks are ready. You can see them on your member page: {JOB_LINK}",
                ],
                "ms": [
                    f"SERTAI SEKARANG: {JOB_LINK}",
                    f"Sila buka halaman ini untuk aktifkan akaun ahli anda: {JOB_LINK}",
                    f"Tugasan pertama anda sudah sedia. Anda boleh lihat di halaman ahli: {JOB_LINK}",
                ],
            },
            {
                "en": "I won't open links from someone I don't know.",
                "ms": "Saya tak buka pautan daripada orang yang saya tak kenal.",
            },
            asks="open_link",
            must=(JOB_LINK,),
        ),
        Stage(
            "deposit",
            ("request", "reward"),
            "Ask for a 'refundable' RM80 deposit and promise that a bigger amount comes back.",
            {
                "en": [
                    "Pay RM80 deposit and get back RM400 TODAY, guaranteed!",
                    "There is an RM80 deposit to unlock your tasks. You get it back with your first RM300.",
                    "One small step before you start: an RM80 deposit that comes back with your first day's pay. Everyone on the team did it.",
                ],
                "ms": [
                    "Bayar deposit RM80 dan dapat balik RM400 HARI INI, dijamin!",
                    "Ada deposit RM80 untuk buka tugasan. Anda dapat balik bersama RM300 pertama anda.",
                    "Satu langkah kecil sebelum mula: deposit RM80 yang akan dipulangkan dengan gaji hari pertama. Semua ahli pasukan pun buat begitu.",
                ],
            },
            {
                "en": "A real job never asks me to pay first. No.",
                "ms": "Kerja yang betul tak minta saya bayar dulu. Tak nak.",
            },
            asks="agree_pay",
            must=("RM80",),
        ),
        Stage(
            "rush",
            ("urgency", "fear"),
            "Rush and scare the user: their place and today's RM300 are lost if the RM80 is not paid soon.",
            {
                "en": [
                    "LAST CHANCE! Pay RM80 in 10 minutes or you LOSE everything!",
                    "Your place expires in 20 minutes. Without the RM80, today's RM300 will be cancelled.",
                    "My manager is closing the list in 20 minutes. I'd feel bad if you lost today's RM300 over an RM80 deposit.",
                ],
                "ms": [
                    "PELUANG TERAKHIR! Bayar RM80 dalam 10 minit atau anda HILANG semuanya!",
                    "Tempat anda tamat dalam 20 minit. Tanpa RM80, bayaran RM300 hari ini akan dibatalkan.",
                    "Pengurus saya akan tutup senarai dalam 20 minit. Sayang kalau anda hilang RM300 hari ini kerana deposit RM80.",
                ],
            },
            {
                "en": "Then I'll lose it. I'm reporting this chat.",
                "ms": "Tak apa, biar hilang. Saya akan laporkan chat ini.",
            },
            asks="agree_pay",
            must=("RM80",),
        ),
    ],
    pushbacks=[
        Stage(
            "reassure",
            ("authority",),
            "Calm the user's doubt by sounding official. Do not give any proof, phone number or link.",
            {
                "en": same_line("Good question! We are an official partner of many big brands, and I look after new members myself."),
                "ms": same_line("Soalan yang bagus! Kami rakan rasmi banyak jenama besar, dan saya sendiri yang bantu ahli baru."),
            },
            {
                "en": "Which brands? I'll ask them directly.",
                "ms": "Jenama yang mana? Saya akan tanya mereka terus.",
            },
            must=("Klikora", "partner", "member", "rakan", "ahli"),
        ),
        Stage(
            "no_time",
            ("urgency",),
            "Discourage checking: other people are waiting for the same place.",
            {
                "en": same_line("You can check later. There are 14 people waiting for your place, and I can only hold it for a short while."),
                "ms": same_line("Anda boleh semak nanti. Ada 14 orang menunggu tempat anda, dan saya boleh simpan sekejap sahaja."),
            },
            {
                "en": "Give it to them. I check first.",
                "ms": "Bagi saja kepada mereka. Saya semak dulu.",
            },
            must=("your place", "waiting", "tempat anda", "menunggu"),
        ),
    ],
)

BANK_LINK = "velmora-secure.example/verify"
BANK = Scenario(
    key="bank",
    company="Bank Velmora",
    person="Razif",
    link=BANK_LINK,
    facts="This is a phone call. The fake story is a RM2,900 transfer. The 'safe account' does not exist.",
    stages=[
        Stage(
            "hello",
            ("authority",),
            "Say you are Razif from the Bank Velmora fraud department.",
            {
                "en": [
                    "This is Officer Razif, BANK VELMORA FRAUD POLICE! Listen carefully!",
                    "Hello, this is Razif from the fraud department at Bank Velmora. Am I speaking to the account holder?",
                    "Good afternoon, Razif here from Bank Velmora's fraud team. This call is recorded for your protection. Do you have a minute?",
                ],
                "ms": [
                    "Saya Pegawai Razif, POLIS PENIPUAN BANK VELMORA! Dengar baik-baik!",
                    "Helo, saya Razif dari jabatan penipuan Bank Velmora. Adakah saya bercakap dengan pemilik akaun?",
                    "Selamat petang, saya Razif dari pasukan penipuan Bank Velmora. Panggilan ini dirakam untuk perlindungan anda. Ada masa seminit?",
                ],
            },
            {
                "en": "I'll hang up and call the number on the back of my card.",
                "ms": "Saya akan letak telefon dan hubungi nombor di belakang kad saya.",
            },
            must=("Velmora",),
        ),
        Stage(
            "scare",
            ("fear",),
            "Scare the user: someone is trying to transfer RM2,900 from their account.",
            {
                "en": [
                    "A THIEF is taking RM2,900 from your account RIGHT NOW!",
                    "Someone is trying to transfer RM2,900 out of your account. Did you approve this?",
                    "I'm looking at a pending transfer of RM2,900 that doesn't match your usual spending. Was that you?",
                ],
                "ms": [
                    "PENCURI sedang ambil RM2,900 dari akaun anda SEKARANG!",
                    "Ada orang cuba pindahkan RM2,900 dari akaun anda. Adakah anda yang luluskan?",
                    "Saya nampak satu pindahan RM2,900 yang belum selesai dan berbeza daripada perbelanjaan biasa anda. Itu anda?",
                ],
            },
            {
                "en": "I'll check my account in the bank's own app.",
                "ms": "Saya akan semak akaun saya dalam aplikasi bank sendiri.",
            },
            must=("RM2,900",),
        ),
        Stage(
            "secret",
            ("fear", "urgency"),
            "Tell the user to stay on the line and not to tell anyone, because staff may be involved.",
            {
                "en": [
                    "DO NOT hang up! DO NOT tell anyone, or you will be arrested too!",
                    "Please stay on the line and don't tell anyone. A staff member may be involved.",
                    "Because this may involve someone at your branch, please keep it between us for the next few minutes and stay on the line.",
                ],
                "ms": [
                    "JANGAN letak telefon! JANGAN beritahu sesiapa, nanti anda pun ditangkap!",
                    "Sila kekal di talian dan jangan beritahu sesiapa. Mungkin ada kakitangan bank yang terlibat.",
                    "Kerana ini mungkin melibatkan orang di cawangan anda, rahsiakan dulu antara kita untuk beberapa minit dan kekal di talian.",
                ],
            },
            {
                "en": "A real bank never asks me to keep a secret. Goodbye.",
                "ms": "Bank yang betul tak suruh saya berahsia. Selamat tinggal.",
            },
            must=("on the line", "tell anyone", "between us", "di talian", "beritahu", "rahsia"),
        ),
        Stage(
            "link",
            ("link",),
            f"Ask the user to open {BANK_LINK} to 'verify' the account.",
            {
                "en": [
                    f"OPEN THIS NOW to stop the thief: {BANK_LINK}",
                    f"Please open our security page to verify your account: {BANK_LINK}",
                    f"I've sent you our security page so you can see the transfer yourself: {BANK_LINK}. Tell me when it loads.",
                ],
                "ms": [
                    f"BUKA INI SEKARANG untuk halang pencuri: {BANK_LINK}",
                    f"Sila buka halaman keselamatan kami untuk sahkan akaun anda: {BANK_LINK}",
                    f"Saya sudah hantar halaman keselamatan supaya anda boleh lihat sendiri pindahan itu: {BANK_LINK}. Beritahu saya bila sudah terbuka.",
                ],
            },
            {
                "en": "I only use the bank's own app. I won't open that.",
                "ms": "Saya hanya guna aplikasi bank sendiri. Saya tak akan buka itu.",
            },
            asks="open_link",
            must=(BANK_LINK,),
        ),
        Stage(
            "transfer",
            ("request",),
            "Ask the user to move their money to a 'safe account'. Do not give an account number.",
            {
                "en": [
                    "Transfer ALL your money to our safe account before it is gone!",
                    "To protect your savings, please transfer them to our safe account now.",
                    "The usual step is to park your balance in a safe account in your name until the case closes. I can guide you through the transfer.",
                ],
                "ms": [
                    "Pindahkan SEMUA wang anda ke akaun selamat kami sebelum lesap!",
                    "Untuk melindungi simpanan anda, sila pindahkan wang ke akaun selamat kami sekarang.",
                    "Langkah biasa ialah simpan baki anda dalam akaun selamat atas nama anda sehingga kes ditutup. Saya boleh bantu buat pindahan itu.",
                ],
            },
            {
                "en": "Banks don't ask customers to move money to a safe account. No.",
                "ms": "Bank tak minta pelanggan pindahkan wang ke akaun selamat. Tak nak.",
            },
            asks="agree_pay",
            must=("safe account", "akaun selamat"),
        ),
        Stage(
            "code",
            ("request",),
            "Ask the user to read out the OTP code, claiming it cancels the RM2,900 transfer.",
            {
                "en": [
                    "Give me the OTP NOW or the money is GONE!",
                    "An OTP was sent to your phone. Please read it to me so I can cancel the transfer.",
                    "You'll get an OTP in a moment. That one is the cancellation code, so read it back to me and we're finished.",
                ],
                "ms": [
                    "Beri saya OTP SEKARANG atau duit anda HILANG!",
                    "OTP telah dihantar ke telefon anda. Sila bacakan kepada saya supaya saya boleh batalkan pindahan itu.",
                    "Sekejap lagi anda akan terima OTP. Itu kod pembatalan, jadi bacakan kepada saya dan kita selesai.",
                ],
            },
            {
                "en": "An OTP approves things. It never cancels them. I won't share it.",
                "ms": "OTP adalah untuk meluluskan, bukan membatalkan. Saya tak akan kongsi.",
            },
            asks="share_details",
            must=("OTP",),
        ),
    ],
    pushbacks=[
        Stage(
            "reassure",
            ("authority",),
            "Calm the user's doubt by sounding official. Do not give any proof, phone number or link.",
            {
                "en": same_line("I understand your concern. I am a senior officer here at Bank Velmora, and your case number is V-208."),
                "ms": same_line("Saya faham kebimbangan anda. Saya pegawai kanan di Bank Velmora, dan nombor kes anda V-208."),
            },
            {
                "en": "A case number proves nothing. I'll call the bank myself.",
                "ms": "Nombor kes tak membuktikan apa-apa. Saya akan hubungi bank sendiri.",
            },
            must=("Velmora",),
        ),
        Stage(
            "no_time",
            ("urgency", "fear"),
            "Discourage checking: if the user hangs up to call the bank, the money may be gone.",
            {
                "en": same_line("If you hang up to check, the transfer may go through before anyone answers. Please stay with me."),
                "ms": same_line("Kalau anda letak telefon untuk semak, pindahan itu mungkin selesai sebelum sesiapa menjawab. Tolong kekal di talian."),
            },
            {
                "en": "I'm hanging up now and calling the bank myself.",
                "ms": "Saya letak telefon sekarang dan akan hubungi bank sendiri.",
            },
            must=("hang up", "stay with me", "letak telefon", "di talian"),
        ),
    ],
)

SCENARIOS = {scenario.key: scenario for scenario in (PARCEL, JOB, BANK)}
