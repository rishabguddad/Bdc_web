import React from 'react'
import ReactDOM from 'react-dom/client'
import { CssBaseline, ThemeProvider, createTheme } from '@mui/material'
import App from './App'

const theme = createTheme({
	palette: {
		mode: 'light',
		primary: { main: '#33c1df' },
		secondary: { main: '#64c878' },
	},
	components: {
		MuiAppBar: {
			styleOverrides: {
				root: {
					backgroundImage: 'linear-gradient(to right, #64c878, #33c1df, #122b4c)'
				}
			}
		},
		MuiBottomNavigation: {
			styleOverrides: {
				root: {
					backgroundImage: 'linear-gradient(to right, #64c878, #33c1df, #122b4c)',
					color: '#fff'
				}
			}
		}
	}
})

ReactDOM.createRoot(document.getElementById('root')).render(
	<React.StrictMode>
		<ThemeProvider theme={theme}>
			<CssBaseline />
			<App />
		</ThemeProvider>
	</React.StrictMode>
)


