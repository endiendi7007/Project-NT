# Add these imports at the top
from app.qr_connect import QRGenerateScreen, QRScanScreen, ManualConnectScreen
from app.group_manager import GroupCreationScreen, GroupInfoScreen

# Update the ContactsScreen class
class ContactsScreen(BoxLayout):
    """Enhanced contacts screen with QR and connection options"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.setup_ui()
    
    def setup_ui(self):
        """Setup enhanced contacts screen"""
        # Header
        header = BoxLayout(
            size_hint_y=None,
            height=dp(56),
            padding=[dp(12), dp(8)]
        )
        
        title = Label(
            text='CONTACTS',
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=sp(20)
        )
        header.add_widget(title)
        self.add_widget(header)
        
        # Connection Methods
        connection_layout = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(180),
            spacing=dp(10),
            padding=[dp(20), dp(10)]
        )
        
        # QR Code Buttons
        qr_layout = BoxLayout(
            size_hint_y=None,
            height=dp(80),
            spacing=dp(10)
        )
        
        generate_qr_btn = HackerButton(
            text='GENERATE MY QR',
            size_hint_y=None,
            height=dp(40)
        )
        generate_qr_btn.bind(on_press=self.show_my_qr)
        
        scan_qr_btn = HackerButton(
            text='SCAN QR CODE',
            size_hint_y=None,
            height=dp(40)
        )
        scan_qr_btn.bind(on_press=self.scan_qr)
        
        qr_layout.add_widget(generate_qr_btn)
        qr_layout.add_widget(scan_qr_btn)
        connection_layout.add_widget(qr_layout)
        
        # Manual Connection
        manual_btn = HackerButton(
            text='MANUAL CONNECTION',
            size_hint_y=None,
            height=dp(40)
        )
        manual_btn.bind(on_press=self.manual_connect)
        connection_layout.add_widget(manual_btn)
        
        # Create Group Button
        group_btn = HackerButton(
            text='CREATE GROUP CHAT',
            size_hint_y=None,
            height=dp(40),
            background_color_custom=(0.1, 0.2, 0.3, 0.8)
        )
        group_btn.bind(on_press=self.create_group)
        connection_layout.add_widget(group_btn)
        
        self.add_widget(connection_layout)
        
        # Contacts List Header
        contacts_header = BoxLayout(
            size_hint_y=None,
            height=dp(30),
            padding=[dp(10), 0]
        )
        
        contacts_title = Label(
            text='MY CONTACTS',
            color=(0.7, 0.7, 0.7, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=sp(14)
        )
        contacts_header.add_widget(contacts_title)
        contacts_header.add_widget(Widget())  # Spacer
        self.add_widget(contacts_header)
        
        # Contacts List
        self.contacts_scroll = ScrollView(do_scroll_x=False)
        self.contacts_list = GridLayout(
            cols=1,
            size_hint_y=None,
            spacing=dp(1),
            padding=[dp(1), dp(1)]
        )
        self.contacts_list.bind(minimum_height=self.contacts_list.setter('height'))
        self.contacts_scroll.add_widget(self.contacts_list)
        self.add_widget(self.contacts_scroll)
        
        # Load contacts
        self.load_contacts()
    
    def load_contacts(self):
        """Load contacts from database"""
        # Sample contacts for demonstration
        sample_contacts = [
            {'name': 'Alice 🔐', 'status': 'Online', 'last_seen': '2 min ago', 'type': 'direct'},
            {'name': 'Bob 🛡️', 'status': 'Offline', 'last_seen': '5 hours ago', 'type': 'direct'},
            {'name': 'Security Team', 'status': 'Online', 'last_seen': 'Now', 'type': 'group'},
            {'name': 'Charlie ⚡', 'status': 'Online', 'last_seen': '10 min ago', 'type': 'direct'},
            {'name': 'Project Discussion', 'status': 'Offline', 'last_seen': '1 day ago', 'type': 'group'},
        ]
        
        for contact in sample_contacts:
            item = ContactListItem(
                contact_name=contact['name'],
                contact_status=contact['status'],
                last_seen=contact['last_seen'],
                is_group=(contact['type'] == 'group')
            )
            self.contacts_list.add_widget(item)
    
    def show_my_qr(self, instance):
        """Show QR code generation screen"""
        qr_screen = QRGenerateScreen()
        popup = Popup(
            title='My QR Code',
            content=qr_screen,
            size_hint=(0.9, 0.9),
            background='assets/images/dark_bg.png'
        )
        popup.open()
    
    def scan_qr(self, instance):
        """Show QR code scanning screen"""
        qr_screen = QRScanScreen()
        popup = Popup(
            title='Scan QR Code',
            content=qr_screen,
            size_hint=(0.9, 0.9),
            background='assets/images/dark_bg.png'
        )
        popup.open()
    
    def manual_connect(self, instance):
        """Show manual connection screen"""
        manual_screen = ManualConnectScreen()
        popup = Popup(
            title='Manual Connection',
            content=manual_screen,
            size_hint=(0.8, 0.8),
            background='assets/images/dark_bg.png'
        )
        popup.open()
    
    def create_group(self, instance):
        """Show group creation screen"""
        group_screen = GroupCreationScreen()
        popup = Popup(
            title='Create Group',
            content=group_screen,
            size_hint=(0.9, 0.9),
            background='assets/images/dark_bg.png'
        )
        popup.open()

class ContactListItem(ButtonBehavior, BoxLayout):
    """Enhanced contact list item with group support"""
    
    contact_name = StringProperty("")
    contact_status = StringProperty("")
    last_seen = StringProperty("")
    is_group = BooleanProperty(False)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = dp(60)
        self.padding = [dp(12), dp(8)]
        self.spacing = dp(12)
        
        # Setup in post_init
        from kivy.clock import Clock
        Clock.schedule_once(self._post_init, 0)
    
    def _post_init(self, dt):
        """Post initialization setup"""
        # Avatar/icon
        avatar_source = 'assets/icons/group.png' if self.is_group else 'assets/icons/user.png'
        avatar = Image(
            source=avatar_source,
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={'center_y': 0.5}
        )
        self.add_widget(avatar)
        
        # Contact info
        info_layout = BoxLayout(orientation='vertical', spacing=dp(2))
        
        # Name
        name_label = Label(
            text=self.contact_name,
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf' if not self.is_group else 'assets/fonts/RobotoMono-Regular.ttf',
            font_size=sp(16),
            size_hint_y=None,
            height=dp(24),
            text_size=(self.width - dp(100), None),
            shorten=True,
            shorten_from='right'
        )
        
        # Status
        status_color = (0.2, 0.8, 0.2, 1) if self.contact_status == 'Online' else (0.5, 0.5, 0.5, 1)
        status_text = f"{self.contact_status} • {self.last_seen}" if not self.is_group else f"Group • {self.last_seen}"
        
        status_label = Label(
            text=status_text,
            color=status_color,
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=sp(12),
            size_hint_y=None,
            height=dp(16)
        )
        
        info_layout.add_widget(name_label)
        info_layout.add_widget(status_label)
        self.add_widget(info_layout)
        
        # Spacer
        self.add_widget(Widget())
        
        # Group indicator or encryption status
        if self.is_group:
            group_indicator = Label(
                text='👥',
                font_size=sp(16),
                size_hint_x=None,
                width=dp(30)
            )
            self.add_widget(group_indicator)
        else:
            lock_icon = Image(
                source='assets/icons/lock.png',
                size_hint_x=None,
                width=dp(20),
                color=(0.3, 0.8, 0.3, 1)
            )
            self.add_widget(lock_icon)
