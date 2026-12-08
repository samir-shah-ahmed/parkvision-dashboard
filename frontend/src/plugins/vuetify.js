import 'vuetify/styles'
import { createVuetify } from 'vuetify'
import {
  VApp, VMain, VContainer, VRow, VCol,
  VBtn, VBtnToggle, VTextField, VCard, VCardTitle, VCardItem,
  VCardText, VCardActions, VForm, VChip, VFileInput, VCheckbox,
  VDataTable, VIcon, VDivider, VAvatar, VSnackbar, VSheet, VSlider, VRangeSlider, VDatePicker, VSelect, VMenu, VAlert, VDialog, VProgressCircular, VProgressLinear, VSwitch,
  VNavigationDrawer, VList, VListItem, VListItemTitle, VListItemSubtitle, VImg, VExpansionPanels, VExpansionPanel, VExpansionPanelText,
  VAppBar, VAppBarTitle, VToolbar, VToolbarTitle, VSpacer, VFooter, VTooltip, VListSubheader, VOverlay, VVirtualScroll, VBadge,
   VTable, VChipGroup, VTabs, VTab, VWindow, VWindowItem
} from 'vuetify/components'
import * as directives from 'vuetify/directives'
import { aliases, mdi } from 'vuetify/iconsets/mdi'
import { h } from 'vue'
import ParkVisIcon from '../components/ParkVisIcon.vue'

const custom = {
  component: (props) => h(ParkVisIcon, props)
}

export default createVuetify({
  theme: {
    defaultTheme: 'parkingVis',
    themes: { parkingVis: { dark: false, colors: {
      background: '#f3f4f6', surface: '#ffffff', primary: '#002856', secondary: '#DAA900', 'on-secondary': '#002856',
      success: '#15803d', error: '#dc2626', warning: '#b45309', info: '#005487',
      'on-background': '#1f2937', 'on-surface': '#1f2937',
    } } },
  },
  defaults: { VBtn: { rounded: 8, elevation: 0 }, VCard: { rounded: 8, elevation: 0 } },
  components: {
    VApp,
    VMain,
    VContainer,
    VRow,
    VCol,
    VBtn,
    VBtnToggle,
    VTextField,
    VCard,
    VCardTitle,
    VCardItem,
    VCardText,
    VCardActions,
    VForm,
    VFileInput,
    VNavigationDrawer,
    VList,
    VListItem,
    VListItemTitle,
    VListItemSubtitle,
    VImg,
    VAppBar,
    VAppBarTitle,
    VToolbar,
    VToolbarTitle,
    VDataTable,
    VIcon,
    VDivider,
    VChip,
    VAvatar,
    VCheckbox,
    VSnackbar,
    VSpacer,
    VSheet,
    VSlider,
    VRangeSlider,
    VDatePicker,
    VSelect,
    VMenu,
    VAlert,
    VDialog,
    VProgressCircular,
    VProgressLinear,
    VSwitch,
    VExpansionPanels,
    VExpansionPanel,
    VExpansionPanelText,
    VFooter,
    VTooltip,
    VListSubheader,
    VOverlay,
    VVirtualScroll,
    VBadge,
    VTabs,
    VTab,
    VWindow,
    VWindowItem,
    VTable,
    VChipGroup
  },
  directives,
  icons: {
    defaultSet: 'mdi',
    aliases: {
      ...aliases,
      'park-vis': custom
    },
    sets: { 
      mdi,
      custom
    }
  }
})
